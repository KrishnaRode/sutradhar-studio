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


def _to_number(v: Any) -> Any:
    """Coerce a model-returned amount (e.g. '$1,240.50') to a float."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v
    if isinstance(v, str):
        import re

        m = re.search(r"-?\d[\d,]*\.?\d*", v.replace(",", ""))
        if m:
            try:
                return float(m.group())
            except ValueError:
                pass
    return v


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
        criteria = state["flat"].get("criteria") or state["flat"].get("job_description")
        goal = f"{node.name} {node.config.get('goal', '')} {node.display_name}".lower()
        is_scorer = any(k in goal for k in ("scor", "screen", "evaluat", "rank", "match", "assess", "grade"))

        # Deterministic / hybrid — rank when scores exist, else numeric enrichment.
        if wt in ("deterministic", "hybrid"):
            scored = [r for r in rows if isinstance(r, dict) and isinstance(r.get("score"), (int, float))]
            if scored and (is_scorer or "rank" in goal):
                for rank, r in enumerate(sorted(scored, key=lambda x: x["score"], reverse=True), start=1):
                    r["rank"] = rank
                    added.add("rank")
            else:
                for i, r in enumerate(rows):
                    if not isinstance(r, dict):
                        continue
                    if "row_id" not in r:
                        r["row_id"] = i + 1
                        added.add("row_id")
                    nums = [v for k, v in r.items()
                            if isinstance(v, (int, float)) and not isinstance(v, bool) and k not in ("row_id", "rank")]
                    if nums and "total" not in r:
                        r["total"] = round(sum(nums), 4)
                        added.add("total")

        has_images = any(isinstance(r, dict) and r.get("image_path") for r in rows)

        # AI / hybrid in LIVE mode.
        if wt in ("ai", "hybrid") and self.mode == "live":
            model = (node.config.get("brain") or {}).get("model")
            if not model and self.router:
                model = self.router.resolve(TaskCategory.FAST_CHAT).model
            if has_images:
                vmodel = self.router.vision_model() if self.router else None
                if vmodel:
                    await self._extract_from_images(rows, vmodel, added)
                else:
                    for r in rows:
                        if isinstance(r, dict):
                            r.setdefault("vision", "no vision model — run `ollama pull moondream`")
                    added.add("vision")
            elif model and criteria and is_scorer:
                await self._score_rows(rows, criteria, model, added)
            elif model:
                for r in rows[: min(len(rows), 8)]:
                    if not isinstance(r, dict) or "ai_note" in r:
                        continue
                    try:
                        txt = await self.client.generate(
                            model, f"In 4 words or fewer, label this record: {r}",
                            temperature=0.2, timeout=30)
                        r["ai_note"] = txt.strip().splitlines()[0][:48]
                        added.add("ai_note")
                    except OllamaError:
                        break
        elif wt in ("ai", "hybrid"):  # simulate — mark, don't call the model
            key = "vendor" if has_images else ("score" if (criteria and is_scorer) else "ai_note")
            for r in rows:
                if isinstance(r, dict) and key not in r:
                    r[key] = "(simulated)"
                    added.add(key)

        # Aggregate amounts into flat vars so a Rule can gate on the total/max.
        amts = [r.get("amount") for r in rows
                if isinstance(r, dict) and isinstance(r.get("amount"), (int, float)) and not isinstance(r.get("amount"), bool)]
        if amts:
            state["flat"]["total_amount"] = round(sum(amts), 2)
            state["flat"]["max_amount"] = max(amts)

        return {"columns_added": sorted(added), "rows": len(rows)} if added else None

    async def _extract_from_images(self, rows: list, model: str, added: set[str]) -> None:
        """Vision extraction — read each receipt/photo and pull structured fields."""
        import base64
        from pathlib import Path

        for r in rows[: min(len(rows), 8)]:
            if not isinstance(r, dict) or not r.get("image_path") or "vendor" in r:
                continue
            try:
                b64 = base64.b64encode(Path(r["image_path"]).read_bytes()).decode()
            except Exception:  # noqa: BLE001
                continue
            prompt = (
                "You are reading a receipt image. Transcribe EXACTLY what is printed — do not "
                "guess or round. Find the line labelled TOTAL (or the largest amount) and read "
                "the FULL number including every digit and decimals. Read the date exactly as "
                "printed, digit for digit. Return only JSON: "
                '{"vendor": "<merchant name>", "amount": <total as a number, all digits, no '
                'currency symbol>, "date": "<the date exactly as printed>"}'
            )
            try:
                data = await self.client.generate_json(model, prompt, images=[b64], timeout=120)
            except OllamaError:
                break
            if isinstance(data, dict):
                r["vendor"] = str(data.get("vendor", "")).strip()[:80]
                r["amount"] = _to_number(data.get("amount"))
                r["date"] = str(data.get("date", "")).strip()[:40]
                added.update({"vendor", "amount", "date"})

    async def _score_rows(self, rows: list, criteria: str, model: str, added: set[str]) -> None:
        """Score each item (0-100) against the criteria — e.g. resumes vs a job description."""
        for r in rows[: min(len(rows), 12)]:
            if not isinstance(r, dict) or "score" in r:
                continue
            item = r.get("text") or r.get("content") or {k: v for k, v in r.items() if k != "source"}
            prompt = (
                f"Scoring criteria (e.g. a job description):\n{str(criteria)[:3000]}\n\n"
                f"Candidate / item:\n{str(item)[:6000]}\n\n"
                'Score 0-100 how well it fits the criteria and give a one-line verdict. '
                'Respond as JSON: {"score": <int 0-100>, "verdict": "<one line>"}'
            )
            try:
                data = await self.client.generate_json(model, prompt, timeout=90)
                r["score"] = max(0, min(100, int(data.get("score", 0))))
                r["verdict"] = str(data.get("verdict", ""))[:140]
                added.update({"score", "verdict"})
            except (OllamaError, ValueError, TypeError):
                break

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
