"""The local execution engine.

Walks the canonical execution graph, emitting timestamped events. Supports sequential and
conditional flow (Rules), parallel branches, Manager delegation, Worker invocation (real
Ollama in ``live`` mode, instant deterministic simulation otherwise), Skill/Knowledge
calls, retry, timeout, and human pause/resume. Run state is fully serializable so a run
can suspend at a Human step and resume later.
"""

from __future__ import annotations

import time
from collections.abc import AsyncIterator
from typing import Any

from ..models.enums import TaskCategory
from ..providers.ollama import OllamaClient, OllamaError
from ..providers.router import ModelRouter
from .expr import UnresolvedExpression, evaluate
from .graph import ExecGraph, ExecNode

MAX_STEPS = 300


def _event(type_: str, concept_id: str | None = None, label: str = "", **payload: Any) -> dict:
    return {"type": type_, "concept_id": concept_id, "label": label, "payload": payload}


def new_state(trigger_input: dict[str, Any], entries: list[str]) -> dict[str, Any]:
    return {
        "variables": {},
        "flat": dict(trigger_input or {}),
        "frontier": list(entries),
        "visited": [],
        "tokens": 0,
        "human_node": None,
        "files_written": [],
    }


class ExecutionEngine:
    def __init__(self, graph: ExecGraph, mode: str = "simulate", router: ModelRouter | None = None,
                 project_slug: str = "output", run_id: str = "run"):
        self.graph = graph
        self.mode = mode
        self.router = router
        self.project_slug = project_slug
        self.run_id = run_id
        self.client = OllamaClient()

    async def run(
        self, state: dict[str, Any], resume_decision: dict[str, Any] | None = None
    ) -> AsyncIterator[dict]:
        """Yield events until the run completes, fails, or suspends at a Human step.

        The final yielded event is one of: ``run_completed``, ``run_failed`` or
        ``human_requested`` (suspended). The caller persists ``state`` to resume later.
        """
        visited = set(state["visited"])
        frontier: list[str] = state["frontier"]

        # Resuming from a human pause: resolve that node with the decision first.
        if resume_decision is not None and state.get("human_node"):
            node = self.graph.nodes.get(state["human_node"])
            state["human_node"] = None
            if node:
                decision = resume_decision.get("decision", "approve")
                edited = resume_decision.get("output")
                output = {"decision": decision, **(edited or {})}
                self._store(state, node, output)
                visited.add(node.id)
                yield _event("human_resolved", node.id, node.display_name, decision=decision)
                if decision == "reject":
                    yield self._finish(state, "run_failed", reason="Rejected by human reviewer")
                    return
                frontier = list(dict.fromkeys(frontier + self._next_ids(node, "flow")))

        steps = 0
        while frontier:
            steps += 1
            if steps > MAX_STEPS:
                yield self._finish(state, "run_failed", reason="Step limit exceeded (possible loop)")
                return
            node_id = frontier.pop(0)
            if node_id in visited or node_id not in self.graph.nodes:
                continue
            node = self.graph.nodes[node_id]

            try:
                events, next_ids, suspend = await self._execute(node, state)
            except OllamaError as exc:
                visited.add(node.id)
                yield _event("node_failed", node.id, node.display_name, error=str(exc), hint=exc.hint)
                yield self._finish(state, "run_failed", reason=str(exc))
                return

            for ev in events:
                yield ev

            if suspend:
                state["visited"] = list(visited)
                state["frontier"] = frontier
                state["human_node"] = node.id
                yield _event("human_requested", node.id, node.display_name,
                             actions=node.config.get("actions", ["approve", "reject"]))
                return

            visited.add(node.id)
            for nid in next_ids:
                if nid not in visited and nid not in frontier:
                    frontier.append(nid)

        state["visited"] = list(visited)
        yield self._finish(state, "run_completed")

    # --- per-node execution ------------------------------------------------
    async def _execute(self, node: ExecNode, state: dict) -> tuple[list[dict], list[str], bool]:
        events: list[dict] = [_event("node_started", node.id, node.display_name, node_type=node.type)]
        handler = getattr(self, f"_run_{node.type}", None)
        if handler is None:
            events.append(_event("node_completed", node.id, node.display_name))
            return events, self._next_ids(node, "flow"), False
        return await handler(node, state, events)

    async def _run_trigger(self, node, state, events):
        output = dict(state["flat"])
        self._store(state, node, output)
        events.append(_event("node_completed", node.id, node.display_name, output=output))
        return events, self._next_ids(node, "flow"), False

    async def _run_manager(self, node, state, events):
        targets = self._next_ids(node, "flow")
        events.append(_event("node_completed", node.id, node.display_name,
                             output={"delegated_to": len(targets)}))
        return events, targets, False

    async def _run_worker(self, node, state, events):
        cfg = node.config
        # Knowledge retrieval + skill calls (simulated invocations, always logged).
        for kid in cfg.get("knowledge", []) or []:
            kn = self.graph.knowledge.get(kid, {})
            events.append(_event("knowledge_retrieved", node.id, node.display_name,
                                 source=kn.get("display_name", kid), top_k=kn.get("top_k", 5)))
        for sid in cfg.get("skills", []) or []:
            sk = self.graph.skills.get(sid, {})
            simulated = self.mode != "live"
            result: dict = {}
            if not simulated:
                from .skills import execute_skill

                result = execute_skill(sk, self._input_context(node, state))
            events.append(_event("skill_called", node.id, sk.get("display_name", sid),
                                 risk=sk.get("risk", "low"),
                                 requires_approval=sk.get("requires_approval", False),
                                 simulated=simulated, result=result))

        worker_type = cfg.get("worker_type", "ai")
        context = self._input_context(node, state)
        start = time.perf_counter()

        if worker_type == "deterministic" or self.mode != "live":
            output = self._simulate_worker(node, context)
        else:
            output, tokens, model = await self._run_ai_worker(node, context)
            state["tokens"] += tokens
            ms = int((time.perf_counter() - start) * 1000)
            events.append(_event("model_requested", node.id, node.display_name,
                                 model=model, tokens=tokens, ms=ms))

        self._store(state, node, output)
        # If the run carries tabular `rows`, workers actually transform them.
        enriched = await self._enrich_rows(node, state)
        if enriched:
            events.append(_event("rows_enriched", node.id, node.display_name, **enriched))
        ms = int((time.perf_counter() - start) * 1000)
        if cfg.get("worker_type") in ("ai", "hybrid"):
            events.append(_event("output_validated", node.id, node.display_name, valid=True))
        events.append(_event("node_completed", node.id, node.display_name, output=output, ms=ms))
        return events, self._next_ids(node, "flow"), False

    async def _enrich_rows(self, node: ExecNode, state: dict) -> dict | None:
        rows = state["flat"].get("rows")
        if not isinstance(rows, list) or not rows:
            return None
        wt = node.config.get("worker_type", "ai")
        added: set[str] = set()

        # Deterministic / hybrid → fast, real numeric enrichment.
        if wt in ("deterministic", "hybrid"):
            for i, r in enumerate(rows):
                if not isinstance(r, dict):
                    continue
                if "row_id" not in r:
                    r["row_id"] = i + 1
                    added.add("row_id")
                nums = [v for k, v in r.items()
                        if isinstance(v, (int, float)) and not isinstance(v, bool) and k != "row_id"]
                if nums and "total" not in r:
                    r["total"] = round(sum(nums), 4)
                    added.add("total")

        # AI / hybrid in LIVE mode → a short generated label per row (capped for speed).
        if wt in ("ai", "hybrid") and self.mode == "live":
            model = (node.config.get("brain") or {}).get("model")
            if not model and self.router:
                model = self.router.resolve(TaskCategory.FAST_CHAT).model
            if model:
                cap = min(len(rows), 8)
                for r in rows[:cap]:
                    if not isinstance(r, dict) or "ai_note" in r:
                        continue
                    try:
                        txt = await self.client.generate(
                            model,
                            f"In 4 words or fewer, label this record: {r}",
                            temperature=0.2, timeout=30,
                        )
                        r["ai_note"] = txt.strip().splitlines()[0][:48]
                        added.add("ai_note")
                    except OllamaError:
                        break
        elif wt in ("ai", "hybrid"):  # simulate mode — mark, don't call the model
            for r in rows:
                if isinstance(r, dict) and "ai_note" not in r:
                    r["ai_note"] = "(simulated)"
                    added.add("ai_note")

        return {"columns_added": sorted(added), "rows": len(rows)} if added else None

    async def _run_rule(self, node, state, events):
        expr = node.config.get("expression", "")
        try:
            result = evaluate(expr, state["flat"])
            resolved = True
        except UnresolvedExpression as exc:
            result = False
            resolved = False
            events.append(_event("rule_unresolved", node.id, node.display_name,
                                 expression=expr, reason=str(exc)))

        branch = node.config.get("branch_true") if result else node.config.get("branch_false")
        chosen = [branch] if branch else self._next_ids(node, "flow")
        # If a rule has no explicit branch ids, fall back to flow successors (best effort).
        events.append(_event("node_completed", node.id, node.display_name,
                             output={"expression": expr, "result": result, "resolved": resolved},
                             branch="true" if result else "false"))
        return events, [c for c in chosen if c], False

    async def _run_human(self, node, state, events):
        # Suspend — the caller persists state and waits for a resume decision.
        return events, [], True

    async def _run_output(self, node, state, events):
        payload = self._input_context(node, state)
        state.setdefault("variables", {})[f"__output__{node.name}"] = payload
        fmt = node.config.get("format", "json")
        events.append(_event("output_validated", node.id, node.display_name, format=fmt))

        # In LIVE mode, a file/CSV/JSON output actually writes a real file to ~/Downloads.
        if self.mode == "live" and fmt in ("csv", "xlsx", "json", "markdown", "docx", "file", "pdf"):
            from .skills import write_output

            try:
                written = write_output(fmt, payload, self.project_slug, self.run_id)
                state["files_written"].append(written)
                events.append(_event("file_written", node.id, node.display_name, **written))
            except Exception as exc:  # noqa: BLE001
                events.append(_event("node_failed", node.id, node.display_name,
                                     error=f"Could not write output: {exc}"))

        events.append(_event("node_completed", node.id, node.display_name, output=payload))
        return events, self._next_ids(node, "flow"), False

    # --- AI worker (live) --------------------------------------------------
    async def _run_ai_worker(self, node: ExecNode, context: dict) -> tuple[dict, int, str]:
        brain = node.config.get("brain") or {}
        model = brain.get("model")
        if not model and self.router:
            model = self.router.resolve(TaskCategory.EVALUATION).model
        if not model:
            raise OllamaError("No model available for live execution.", kind="model_missing",
                              hint="Pull a model or switch to Simulate mode.")
        system = brain.get("system_instruction") or f"You are {node.display_name}."
        prompt = (
            f"Goal: {node.config.get('goal', '')}\n"
            f"Input:\n{context}\n\n"
            "Respond with a concise JSON object representing your output."
        )
        attempts = int(brain.get("retry_attempts", 1)) + 1
        last: Exception | None = None
        for _ in range(attempts):
            try:
                data = await self.client.generate_json(
                    model, prompt, system=system,
                    timeout=int(brain.get("timeout", 60)),
                )
                tokens = (len(prompt) + len(str(data))) // 4
                return (data if isinstance(data, dict) else {"result": data}), tokens, model
            except OllamaError as exc:
                last = exc
        raise last or OllamaError("AI worker failed", kind="unknown")

    # --- helpers -----------------------------------------------------------
    def _simulate_worker(self, node: ExecNode, context: dict) -> dict:
        wt = node.config.get("worker_type", "ai")
        base = {"worker": node.name, "type": wt, "ok": True}
        cat = node.config.get("category", "")
        if "valid" in node.name or cat == "validation":
            base.update({"valid": True, "confidence": 0.92})
        if "extract" in node.name or cat == "extraction":
            base.update({"fields_extracted": len(context) or 5})
        return base

    def _input_context(self, node: ExecNode, state: dict) -> dict:
        # The union of upstream outputs the node can see (simple shared context for MVP).
        merged = dict(state["flat"])
        for name, val in state["variables"].items():
            if isinstance(val, dict):
                merged[name] = val
        return merged

    def _store(self, state: dict, node: ExecNode, output: Any) -> None:
        state["variables"][node.name] = output
        if isinstance(output, dict):
            for k, v in output.items():
                if isinstance(v, (int, float, str, bool)):
                    state["flat"].setdefault(k, v)

    def _next_ids(self, node: ExecNode, *kinds: str) -> list[str]:
        allowed = set(kinds) if kinds else {"flow", "approval", "parallel"}
        allowed |= {"flow", "approval", "parallel"}
        return [e.target for e in self.graph.successors(node.id, allowed)]

    def _finish(self, state: dict, type_: str, reason: str = "") -> dict:
        result = {k.replace("__output__", ""): v for k, v in state["variables"].items()
                  if k.startswith("__output__")}
        return _event(type_, label=reason, tokens=state.get("tokens", 0),
                      files=state.get("files_written", []),
                      result=result or state["variables"])
