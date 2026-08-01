"""Architecture validation — deterministic checks over the canonical graph.

"Validation succeeded" is only ever reported when these checks actually ran. No model
is involved. The checks mirror the architect-pipeline Stage 8 contract.
"""

from __future__ import annotations

from datetime import UTC, datetime

from ..models.enums import ConceptType, ValidationSeverity, WorkerType
from ..models.spec import ProjectSpec, ValidationIssue, ValidationResult


def validate_spec(spec: ProjectSpec) -> ValidationResult:
    issues: list[ValidationIssue] = []
    c = spec.concepts

    ids = c.all_ids()
    incoming: dict[str, int] = {i: 0 for i in ids}
    outgoing: dict[str, int] = {i: 0 for i in ids}
    adj: dict[str, list[str]] = {i: [] for i in ids}
    for conn in spec.connections:
        if conn.source in outgoing:
            outgoing[conn.source] += 1
            adj[conn.source].append(conn.target)
        if conn.target in incoming:
            incoming[conn.target] += 1

    def add(sev: ValidationSeverity, code: str, msg: str, cid: str | None = None, fix: str | None = None):
        issues.append(ValidationIssue(severity=sev, code=code, message=msg, concept_id=cid, suggestion=fix))

    # Emptiness
    if c.count() == 0:
        add(ValidationSeverity.INFO, "empty", "The architecture has no concepts yet.")
        return _finish(issues)

    # A workflow needs a starting point.
    if not c.triggers:
        add(ValidationSeverity.WARNING, "no_trigger",
            "No Trigger defined — nothing starts this workflow.",
            fix="Add a Trigger (e.g. manual input or file upload).")

    # A workflow should produce something.
    if not c.outputs:
        add(ValidationSeverity.WARNING, "no_output",
            "No Output defined — the workflow produces no result.",
            fix="Add an Output concept for the final result.")

    # Unreachable / disconnected concepts (ignore Skill/Knowledge which attach to workers).
    for group_attr in ("managers", "workers", "rules", "humans", "outputs"):
        for concept in getattr(c, group_attr):
            if incoming.get(concept.id, 0) == 0 and concept.type != ConceptType.TRIGGER:
                if not (concept.type == ConceptType.MANAGER and c.count() <= 2):
                    add(ValidationSeverity.WARNING, "unreachable",
                        f"'{concept.display_name}' has no incoming connection.",
                        cid=concept.id, fix="Connect an upstream concept into it.")

    # Outputs without an upstream source.
    for out in c.outputs:
        if incoming.get(out.id, 0) == 0:
            add(ValidationSeverity.ERROR, "orphan_output",
                f"Output '{out.display_name}' has no upstream source.",
                cid=out.id, fix="Connect a Worker or Manager into this Output.")

    # Rules must branch.
    for rule in c.rules:
        if not rule.branch_true and not rule.branch_false and outgoing.get(rule.id, 0) < 2:
            add(ValidationSeverity.WARNING, "rule_no_branch",
                f"Rule '{rule.display_name}' does not define both branches.",
                cid=rule.id, fix="Define true/false targets so the decision routes somewhere.")

    # Humans need a resume path.
    for human in c.humans:
        if not human.resume_target and outgoing.get(human.id, 0) == 0:
            add(ValidationSeverity.WARNING, "human_no_resume",
                f"Human step '{human.display_name}' has no resume path.",
                cid=human.id, fix="Connect where the workflow continues after approval.")

    # Skills should be assigned to a worker/manager.
    assigned_skills = {s for w in c.workers for s in w.skills}
    assigned_skills |= {s for m in c.managers if m.brain for s in []}
    for skill in c.skills:
        used = any(skill.id in w.skills or skill.name in w.skills for w in c.workers)
        if not used and incoming.get(skill.id, 0) == 0:
            add(ValidationSeverity.INFO, "unused_skill",
                f"Skill '{skill.display_name}' is not assigned to any Worker.",
                cid=skill.id, fix="Assign it to a Worker or remove it.")

    # Unsafe capabilities without human approval.
    high_risk = [s for s in c.skills if s.risk.value == "high"]
    for skill in high_risk:
        if not skill.requires_approval and not c.humans:
            add(ValidationSeverity.WARNING, "unsafe_capability",
                f"High-risk Skill '{skill.display_name}' has no approval gate.",
                cid=skill.id, fix="Require approval or add a Human step before it.")

    # AI used where a Rule would do (heuristic: worker whose responsibility looks like a threshold).
    for w in c.workers:
        text = f"{w.responsibility} {w.goal}".lower()
        if w.worker_type == WorkerType.AI and any(
            k in text for k in ("greater than", "less than", "threshold", "equals", "compare amount")
        ):
            add(ValidationSeverity.INFO, "ai_overuse",
                f"Worker '{w.display_name}' looks like a deterministic threshold check.",
                cid=w.id, fix="Consider replacing with a Rule (no LLM needed).")

    # Missing structured output on AI workers with strict validation.
    for w in c.workers:
        if w.worker_type in (WorkerType.AI, WorkerType.HYBRID) and w.brain:
            if w.outputs.validation == "strict" and not w.outputs.schema_:
                add(ValidationSeverity.INFO, "missing_schema",
                    f"AI Worker '{w.display_name}' promises strict output but has no schema.",
                    cid=w.id, fix="Define an output JSON schema.")

    # Cycles without an exit (retry/loop edges are allowed to cycle).
    if _has_cycle_without_exit(ids, adj, spec):
        add(ValidationSeverity.WARNING, "cycle_no_exit",
            "A loop exists without a Rule/Human exit condition.",
            fix="Add a Rule that can break the loop.")

    # Persistence hint.
    if c.outputs and not any(o.format.value in ("db", "file") for o in c.outputs) \
            and "persist" in " ".join(spec.requirement.persistence).lower():
        add(ValidationSeverity.INFO, "missing_persistence",
            "Requirement mentions persistence but no DB/file Output exists.",
            fix="Add a persistence Output or Worker.")

    return _finish(issues)


def _has_cycle_without_exit(ids, adj, spec: ProjectSpec) -> bool:
    exit_ids = {r.id for r in spec.concepts.rules} | {h.id for h in spec.concepts.humans}
    color: dict[str, int] = {}

    def dfs(u: str) -> bool:
        color[u] = 1
        for v in adj.get(u, []):
            if color.get(v, 0) == 1 and v not in exit_ids and u not in exit_ids:
                return True
            if color.get(v, 0) == 0 and dfs(v):
                return True
        color[u] = 2
        return False

    return any(color.get(i, 0) == 0 and dfs(i) for i in ids)


def _finish(issues: list[ValidationIssue]) -> ValidationResult:
    if any(i.severity == ValidationSeverity.ERROR for i in issues):
        status = "errors"
    elif any(i.severity == ValidationSeverity.WARNING for i in issues):
        status = "warnings"
    else:
        status = "ok"
    return ValidationResult(
        status=status,
        issues=issues,
        ran_at=datetime.now(UTC).isoformat(),
    )
