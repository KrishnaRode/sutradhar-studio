"""The architect pipeline orchestrator.

Runs eight inspectable stages, streaming events over an async generator. Models emit
names; this module deterministically assembles the canonical :class:`ProjectSpec` (IDs,
brains, connections) and persists it. Stage 8 (validation) is pure Python.
"""

from __future__ import annotations

import time
from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ValidationError

from ..models.enums import (
    ConnectionKind,
    Framework,
    KnowledgeSource,
    ManagerMode,
    MemoryScope,
    OutputFormat,
    OutputProfile,
    RiskTier,
    SkillImpl,
    TaskCategory,
    TriggerKind,
    WorkerType,
)
from ..models.spec import (
    Brain,
    Connection,
    Decision,
    Human,
    Knowledge,
    LayoutEntry,
    Manager,
    Output,
    ProjectSpec,
    Rule,
    Skill,
    Trigger,
    Worker,
)
from ..projects.service import ProjectService, _layered_layout
from ..providers.ollama import OllamaClient, OllamaError
from ..providers.router import ModelRouter
from ..storage.db import session_scope
from ..storage.orm import ArchitectJobRow, ClarificationRow
from ..validation.validator import validate_spec
from . import prompts, schemas

STAGES = [
    ("interpret", "Understanding the requirement"),
    ("decompose", "Identifying responsibilities"),
    ("classify", "Classifying AI and deterministic work"),
    ("generate", "Designing Workers, Skills, Rules and paths"),
    ("framework", "Selecting the framework"),
    ("technology", "Choosing a minimal stack"),
    ("clarify", "Preparing contextual questions"),
    ("validate", "Validating the architecture"),
]


def _ev(event: str, **data: Any) -> dict[str, Any]:
    return {"event": event, "data": data}


class ArchitectPipeline:
    def __init__(self, project_id: str):
        self.project_id = project_id
        self.client = OllamaClient()
        self.job_id = str(uuid4())

    async def run(self) -> AsyncIterator[dict[str, Any]]:
        router = await ModelRouter.load(self._overrides())
        reasoning = router.resolve(TaskCategory.ARCHITECTURE_PLANNING).model
        extraction = router.resolve(TaskCategory.STRUCTURED_EXTRACTION).model
        # Light stages (clarify) use the smallest installed model for speed; heavy
        # planning/generation stays on the reasoning model for quality.
        fast = router.smallest() or router.resolve(TaskCategory.FAST_CHAT).model

        if not reasoning:
            yield _ev(
                "error",
                message="No Ollama model is installed.",
                hint="Pull one, e.g. `ollama pull qwen2.5:7b-instruct`, then retry.",
            )
            return

        spec = self._load_spec()
        if spec is None:
            yield _ev("error", message="Project not found.")
            return

        raw = spec.requirement.raw.strip()
        if not raw:
            yield _ev("error", message="Describe an idea first — the requirement is empty.")
            return

        self._init_job(reasoning)
        yield _ev("job", job_id=self.job_id, model=reasoning, started_at=time.time())

        stage_outputs: dict[str, Any] = {}
        try:
            # Stage 1 — interpret
            interp = await self._stage(
                "interpret", extraction, prompts.SYSTEM_ARCHITECT,
                prompts.interpret_prompt(raw), None, stage_outputs,
            )
            spec.requirement = spec.requirement.model_copy(update=self._clean_interp(interp))
            yield _ev("stage", stage="interpret", status="done",
                      insight=f"Goal: {spec.requirement.goal or '—'}", output=interp)

            # Fit check — is an agentic workflow even the right shape? Keep simple ideas minimal.
            # Uses the reasoning model (the small/fast model can't make this judgement reliably).
            fit = await self._assess_fit(interp, reasoning)
            spec.fit = fit or None
            minimal = bool(fit and fit.get("fit") in ("marginal", "poor"))
            if minimal:
                yield _ev("fit", **fit)

            # Stage 2 — decompose
            decomp = await self._stage(
                "decompose", reasoning, prompts.SYSTEM_ARCHITECT,
                prompts.decompose_prompt(interp, minimal), schemas.DecomposeOut, stage_outputs,
            )
            resp = decomp.get("responsibilities", [])
            yield _ev("stage", stage="decompose", status="done",
                      insight=f"Identified {len(resp)} responsibilities", output=decomp)

            # Stage 3 — classify
            classified = await self._stage(
                "classify", reasoning, prompts.SYSTEM_ARCHITECT,
                prompts.classify_prompt(interp, resp), schemas.ClassifyOut, stage_outputs,
            )
            cls = classified.get("classifications", [])
            ai_n = sum(1 for c in cls if c.get("component_type") == "ai_worker")
            det_n = sum(1 for c in cls if "deterministic" in c.get("component_type", "")
                        or c.get("component_type") in ("rule", "skill"))
            yield _ev("stage", stage="classify", status="done",
                      insight=f"{ai_n} AI, {det_n} deterministic components", output=classified)

            # Stage 4 — generate
            generated = await self._stage(
                "generate", reasoning, prompts.SYSTEM_ARCHITECT,
                prompts.generate_prompt(interp, cls, minimal), schemas.GenerateOut, stage_outputs,
            )
            gen = schemas.GenerateOut.model_validate(generated)
            self._assemble(spec, gen, router)
            yield _ev("stage", stage="generate", status="done",
                      insight=f"Assembled {spec.concepts.count()} concepts", output=generated)
            for concept_type, items in _concept_summary(spec):
                yield _ev("concept", op="add", concept_type=concept_type, names=items)

            # Stage 5 — framework
            fw = await self._stage(
                "framework", reasoning, prompts.SYSTEM_ARCHITECT,
                prompts.framework_prompt(interp, generated), schemas.FrameworkOut, stage_outputs,
            )
            spec.technology.framework = _coerce_framework(fw.get("framework"))
            spec.technology.framework_reason = fw.get("reason", "")
            spec.decisions.append(Decision(topic="Framework",
                                           decision=spec.technology.framework.value,
                                           reason=spec.technology.framework_reason))
            yield _ev("stage", stage="framework", status="done",
                      insight=f"Framework: {spec.technology.framework.value}", output=fw)

            # Stage 6 — technology
            tech = await self._stage(
                "technology", reasoning, prompts.SYSTEM_ARCHITECT,
                prompts.technology_prompt(interp, spec.technology.framework.value),
                schemas.TechnologyOut, stage_outputs,
            )
            if tech.get("stack"):
                spec.technology.stack = tech["stack"]
            spec.technology.output_profile = _coerce_profile(tech.get("output_profile"))
            yield _ev("stage", stage="technology", status="done",
                      insight="Stack: " + ", ".join(spec.technology.stack), output=tech)

            # Stage 7 — clarify (fast model)
            clarify: dict[str, Any] = {"questions": []}
            try:
                clarify = await self._stage(
                    "clarify", fast, prompts.SYSTEM_FAST,
                    prompts.clarify_prompt(interp, generated), schemas.ClarifyOut, stage_outputs,
                )
            except OllamaError:
                stage_outputs["clarify"] = clarify
            questions = clarify.get("questions", [])[:5]
            self._save_clarifications(questions)
            yield _ev("stage", stage="clarify", status="done",
                      insight=f"{len(questions)} clarifying question(s)", output={"questions": questions})

            # Stage 8 — validate (deterministic)
            _layered_layout(spec)
            spec.validation = validate_spec(spec)
            stage_outputs["validate"] = spec.validation.model_dump(mode="json")
            self._persist(spec)
            self._finish_job("done", stage_outputs)
            yield _ev("stage", stage="validate", status="done",
                      insight=f"Validation: {spec.validation.status}",
                      output=spec.validation.model_dump(mode="json"))
            yield _ev("done", status=spec.validation.status,
                      concepts=spec.concepts.count(),
                      framework=spec.technology.framework.value)
        except OllamaError as exc:
            self._finish_job("error", stage_outputs, error=str(exc))
            yield _ev("error", message=str(exc), kind=exc.kind, hint=exc.hint)
        except Exception as exc:  # noqa: BLE001
            self._finish_job("error", stage_outputs, error=str(exc))
            yield _ev("error", message=f"Pipeline failed: {exc}")

    async def _assess_fit(self, interp: dict[str, Any], model: str | None) -> dict[str, Any]:
        """Quick judgement on whether an agentic workflow suits this idea at all."""
        if not model:
            return {}
        try:
            data = await self.client.generate_json(
                model, prompts.fit_prompt(interp), system=prompts.SYSTEM_FAST
            )
            schemas.FitOut.model_validate(data)
            return {"fit": data.get("fit", "good"), "reason": data.get("reason", ""),
                    "recommendation": data.get("recommendation", "")}
        except Exception:  # noqa: BLE001
            return {}

    # --- stage runner with one repair pass ---------------------------------
    async def _stage(self, name: str, model: str, system: str, prompt: str,
                     schema_cls: type[BaseModel] | None, outputs: dict[str, Any]) -> dict[str, Any]:
        self._mark_stage(name)
        start = time.perf_counter()
        data = await self.client.generate_json(model, prompt, system=system)
        if isinstance(data, list):
            data = {"items": data}
        if schema_cls is not None:
            try:
                schema_cls.model_validate(data)
            except ValidationError as ve:
                repair = (
                    f"{prompt}\n\nYour previous JSON failed validation with:\n{ve}\n"
                    "Return corrected JSON only."
                )
                data = await self.client.generate_json(model, repair, system=system)
                schema_cls.model_validate(data)  # raise honestly if still broken
        elapsed = int((time.perf_counter() - start) * 1000)
        outputs[name] = {"ms": elapsed, "output": data}
        return data

    # --- assembly (names -> canonical concepts + connections) --------------
    def _assemble(self, spec: ProjectSpec, gen: schemas.GenerateOut, router: ModelRouter) -> None:
        spec.concepts = type(spec.concepts)()  # reset
        spec.connections = []
        spec.layout = {}
        name_to_id: dict[str, str] = {}
        worker_brain_model = router.resolve(TaskCategory.ARCHITECTURE_PLANNING).model

        def reg(name: str, cid: str) -> None:
            name_to_id[name.strip().lower()] = cid

        def rid(name: str | None) -> str | None:
            if not name:
                return None
            return name_to_id.get(name.strip().lower())

        # Skills first (workers reference them).
        for s in gen.skills:
            skill = Skill(
                name=s.name, capability=s.capability,
                risk=_enum(RiskTier, s.risk, RiskTier.LOW),
                requires_approval=s.requires_approval or s.risk == "high",
                impl=_enum(SkillImpl, s.impl, SkillImpl.BUILTIN),
                dry_run_supported=s.risk == "high",
            ).with_defaults()
            spec.concepts.skills.append(skill)
            reg(s.name, skill.id)

        for k in gen.knowledge:
            kn = Knowledge(name=k.name, description=k.description,
                           source=_enum(KnowledgeSource, k.source, KnowledgeSource.DOCUMENTS)).with_defaults()
            spec.concepts.knowledge.append(kn)
            reg(k.name, kn.id)

        if gen.trigger:
            tr = Trigger(name=gen.trigger.name, description=gen.trigger.description,
                         kind=_enum(TriggerKind, gen.trigger.kind, TriggerKind.MANUAL)).with_defaults()
            spec.concepts.triggers.append(tr)
            reg(gen.trigger.name, tr.id)

        if gen.manager:
            mg = Manager(name=gen.manager.name, description=gen.manager.description,
                         mode=_enum(ManagerMode, gen.manager.mode, ManagerMode.DETERMINISTIC),
                         strategy=gen.manager.strategy or "sequential").with_defaults()
            spec.concepts.managers.append(mg)
            reg(gen.manager.name, mg.id)

        for w in gen.workers:
            wtype = _enum(WorkerType, w.worker_type, WorkerType.AI)
            brain = None
            if wtype in (WorkerType.AI, WorkerType.HYBRID):
                brain = Brain(
                    model=worker_brain_model,
                    system_instruction=_worker_system_instruction(w.goal, w.responsibility),
                )
            worker = Worker(
                name=w.name, responsibility=w.responsibility, goal=w.goal,
                category=w.category or "general", worker_type=wtype, brain=brain,
                knowledge=[rid(kn) for kn in w.knowledge if rid(kn)],
                memory=_enum(MemoryScope, w.memory, MemoryScope.NONE),
            ).with_defaults()
            # Map skill names -> ids; create a builtin skill if referenced but undeclared.
            for sk_name in w.skills:
                sid = rid(sk_name)
                if sid is None:
                    created = Skill(name=sk_name, capability=sk_name.replace("_", " ")).with_defaults()
                    spec.concepts.skills.append(created)
                    reg(sk_name, created.id)
                    sid = created.id
                worker.skills.append(sid)
            spec.concepts.workers.append(worker)
            reg(w.name, worker.id)

        for h in gen.humans:
            hu = Human(name=h.name, description=h.description, actions=h.actions or ["approve", "reject"]).with_defaults()
            spec.concepts.humans.append(hu)
            reg(h.name, hu.id)

        for o in gen.outputs:
            out = Output(name=o.name, description=o.description,
                         format=_enum(OutputFormat, o.format, OutputFormat.JSON)).with_defaults()
            spec.concepts.outputs.append(out)
            reg(o.name, out.id)

        for r in gen.rules:
            rule = Rule(name=r.name, expression=r.expression,
                        branch_true=rid(r.on_true), branch_false=rid(r.on_false)).with_defaults()
            spec.concepts.rules.append(rule)
            reg(r.name, rule.id)

        # Resolve human resume targets now that everything is registered.
        for h in gen.humans:
            target = rid(h.resume)
            if target:
                hu = next((x for x in spec.concepts.humans if x.name == h.name), None)
                if hu:
                    hu.resume_target = target

        # Connections from flow, rule branches, and human resume.
        seen: set[tuple[str, str, str]] = set()

        def link(src: str | None, tgt: str | None, kind: ConnectionKind, label: str | None = None):
            if not src or not tgt or src == tgt:
                return
            key = (src, tgt, kind.value)
            if key in seen:
                return
            seen.add(key)
            spec.connections.append(Connection(source=src, target=tgt, kind=kind, label=label))

        human_ids = {h.id for h in spec.concepts.humans}
        for pair in gen.flow:
            if len(pair) != 2:
                continue
            s, t = rid(pair[0]), rid(pair[1])
            kind = ConnectionKind.APPROVAL if t in human_ids else ConnectionKind.FLOW
            link(s, t, kind)
        for r in gen.rules:
            link(rid(r.name), rid(r.on_true), ConnectionKind.FLOW, "true")
            link(rid(r.name), rid(r.on_false), ConnectionKind.FLOW, "false")
        for h in gen.humans:
            link(rid(h.name), rid(h.resume), ConnectionKind.FLOW, "resume")

        # Connectivity repair — a small model sometimes drops an edge, leaving the Manager
        # or a Worker dangling. Deterministically wire obvious gaps so the graph is reachable.
        self._repair_connectivity(spec, link)

        # Seed layout so the canvas renders immediately.
        for cid in spec.concepts.all_ids():
            spec.layout.setdefault(cid, LayoutEntry())

    @staticmethod
    def _repair_connectivity(spec: ProjectSpec, link) -> None:
        incoming: dict[str, int] = {cid: 0 for cid in spec.concepts.all_ids()}
        outgoing: dict[str, int] = {cid: 0 for cid in spec.concepts.all_ids()}
        for c in spec.connections:
            incoming[c.target] = incoming.get(c.target, 0) + 1
            outgoing[c.source] = outgoing.get(c.source, 0) + 1

        triggers = [t.id for t in spec.concepts.triggers]
        managers = [m.id for m in spec.concepts.managers]

        # A dangling Manager → wire the trigger into it.
        for mid in managers:
            if incoming.get(mid, 0) == 0 and triggers:
                link(triggers[0], mid, ConnectionKind.FLOW)
                incoming[mid] += 1

        # Workers with no incoming edge → attach them to the Manager, else the Trigger.
        upstream = managers[0] if managers else (triggers[0] if triggers else None)
        if upstream:
            for w in spec.concepts.workers:
                if incoming.get(w.id, 0) == 0 and w.id != upstream:
                    link(upstream, w.id, ConnectionKind.FLOW)
                    incoming[w.id] += 1
                    outgoing[upstream] = outgoing.get(upstream, 0) + 1

        # Outputs with no incoming edge → attach the last worker that has no outgoing edge.
        sink_workers = [w.id for w in spec.concepts.workers if outgoing.get(w.id, 0) == 0]
        producer = sink_workers[-1] if sink_workers else (
            spec.concepts.workers[-1].id if spec.concepts.workers else upstream
        )
        if producer:
            for o in spec.concepts.outputs:
                if incoming.get(o.id, 0) == 0:
                    link(producer, o.id, ConnectionKind.FLOW)
                    incoming[o.id] += 1

    # --- persistence helpers ----------------------------------------------
    def _overrides(self) -> dict[str, str]:
        from ..settings.service import SettingsService

        with session_scope() as s:
            return SettingsService(s).model_overrides()

    def _load_spec(self) -> ProjectSpec | None:
        with session_scope() as s:
            return ProjectService(s).get(self.project_id)

    def _persist(self, spec: ProjectSpec) -> None:
        with session_scope() as s:
            ProjectService(s).save(spec)

    def _init_job(self, model: str) -> None:
        with session_scope() as s:
            s.add(ArchitectJobRow(id=self.job_id, project_id=self.project_id,
                                  status="running", stage="interpret", stages_json=[]))

    def _mark_stage(self, name: str) -> None:
        with session_scope() as s:
            row = s.get(ArchitectJobRow, self.job_id)
            if row:
                row.stage = name

    def _finish_job(self, status: str, outputs: dict[str, Any], error: str | None = None) -> None:
        with session_scope() as s:
            row = s.get(ArchitectJobRow, self.job_id)
            if row:
                row.status = status
                row.stages_json = [{"stage": k, **v} if isinstance(v, dict) else {"stage": k, "output": v}
                                   for k, v in outputs.items()]
                row.error = error

    def _save_clarifications(self, questions: list[dict[str, Any]]) -> None:
        with session_scope() as s:
            s.query(ClarificationRow).filter(ClarificationRow.project_id == self.project_id,
                                             ClarificationRow.answer.is_(None)).delete()
            for q in questions:
                s.add(ClarificationRow(
                    id=str(uuid4()), project_id=self.project_id,
                    question=q.get("question", ""), options_json=q.get("options", []),
                    priority=q.get("priority", "medium"), affects=q.get("affects", ""),
                ))

    @staticmethod
    def _clean_interp(interp: dict[str, Any]) -> dict[str, Any]:
        allowed = {"goal", "users", "inputs", "outputs", "business_rules", "data_sources",
                   "integrations", "constraints", "human_approvals", "persistence",
                   "deployment", "interface", "uncertainties"}
        return {k: v for k, v in interp.items() if k in allowed and v is not None}


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def _enum(enum_cls, value, default):
    try:
        return enum_cls(value)
    except (ValueError, TypeError):
        return default


def _coerce_framework(value: str | None) -> Framework:
    return _enum(Framework, value, Framework.CUSTOM_PYTHON)


def _coerce_profile(value: str | None) -> OutputProfile:
    return _enum(OutputProfile, value, OutputProfile.BACKEND_API)


def _worker_system_instruction(goal: str, responsibility: str) -> str:
    return (
        f"You are a focused worker in an agentic application. Your single responsibility: "
        f"{responsibility or goal}. Goal: {goal}. Produce only the structured result asked "
        f"of you; do not perform work outside this responsibility."
    )


def _concept_summary(spec: ProjectSpec):
    groups = [
        ("trigger", [c.display_name for c in spec.concepts.triggers]),
        ("manager", [c.display_name for c in spec.concepts.managers]),
        ("worker", [c.display_name for c in spec.concepts.workers]),
        ("skill", [c.display_name for c in spec.concepts.skills]),
        ("knowledge", [c.display_name for c in spec.concepts.knowledge]),
        ("rule", [c.display_name for c in spec.concepts.rules]),
        ("human", [c.display_name for c in spec.concepts.humans]),
        ("output", [c.display_name for c in spec.concepts.outputs]),
    ]
    return [(t, names) for t, names in groups if names]
