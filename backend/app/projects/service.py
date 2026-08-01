"""Project service — higher-level operations over the canonical spec."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from ..models.enums import ConceptType, ConnectionKind
from ..models.spec import (
    Connection,
    Human,
    Knowledge,
    LayoutEntry,
    Manager,
    Meta,
    Output,
    ProjectSpec,
    Rule,
    Skill,
    Trigger,
    Worker,
)
from ..validation.validator import validate_spec
from .repository import ProjectRepository, slugify

_CONCEPT_MODELS: dict[ConceptType, type] = {
    ConceptType.MANAGER: Manager,
    ConceptType.WORKER: Worker,
    ConceptType.SKILL: Skill,
    ConceptType.KNOWLEDGE: Knowledge,
    ConceptType.RULE: Rule,
    ConceptType.HUMAN: Human,
    ConceptType.TRIGGER: Trigger,
    ConceptType.OUTPUT: Output,
}

_CONCEPT_LIST_ATTR: dict[ConceptType, str] = {
    ConceptType.MANAGER: "managers",
    ConceptType.WORKER: "workers",
    ConceptType.SKILL: "skills",
    ConceptType.KNOWLEDGE: "knowledge",
    ConceptType.RULE: "rules",
    ConceptType.HUMAN: "humans",
    ConceptType.TRIGGER: "triggers",
    ConceptType.OUTPUT: "outputs",
}


class ProjectService:
    def __init__(self, session: Session):
        self.repo = ProjectRepository(session)

    # --- lifecycle ---------------------------------------------------------
    def list(self) -> list[ProjectSpec]:
        return self.repo.list()

    def get(self, project_id: str) -> ProjectSpec | None:
        return self.repo.get(project_id)

    def create(self, name: str, description: str = "", raw_requirement: str = "") -> ProjectSpec:
        spec = ProjectSpec(
            meta=Meta(name=name, slug=slugify(name), description=description),
        )
        spec.requirement.raw = raw_requirement
        return self.repo.create(spec)

    def import_spec(self, data: dict[str, Any]) -> ProjectSpec:
        spec = ProjectSpec.model_validate(data)
        # Fresh identity avoids clobbering an existing project on import.
        if self.repo.get(spec.id) is not None:
            spec = ProjectSpec.model_validate({**data, "id": ProjectSpec().id})
        return self.repo.create(spec)

    def update_meta(self, project_id: str, **fields: Any) -> ProjectSpec | None:
        spec = self.repo.get(project_id)
        if not spec:
            return None
        for key, value in fields.items():
            if value is None:
                continue
            if hasattr(spec.meta, key):
                setattr(spec.meta, key, value)
        if "name" in fields and fields["name"]:
            spec.meta.slug = slugify(fields["name"])
        return self.repo.save(spec)

    def delete(self, project_id: str) -> bool:
        return self.repo.delete(project_id)

    def save(self, spec: ProjectSpec) -> ProjectSpec:
        return self.repo.save(spec)

    # --- concepts ----------------------------------------------------------
    def add_concept(self, project_id: str, payload: dict[str, Any]) -> ProjectSpec | None:
        spec = self.repo.get(project_id)
        if not spec:
            return None
        ctype = ConceptType(payload["type"])
        model_cls = _CONCEPT_MODELS[ctype]
        concept = model_cls.model_validate(payload)
        concept.with_defaults()
        getattr(spec.concepts, _CONCEPT_LIST_ATTR[ctype]).append(concept)
        spec.layout.setdefault(concept.id, LayoutEntry(**payload.get("layout", {})))
        return self.repo.save(spec)

    def update_concept(self, project_id: str, cid: str, patch: dict[str, Any]) -> ProjectSpec | None:
        spec = self.repo.get(project_id)
        if not spec:
            return None
        for attr in _CONCEPT_LIST_ATTR.values():
            group = getattr(spec.concepts, attr)
            for i, concept in enumerate(group):
                if concept.id == cid:
                    merged = {**concept.model_dump(by_alias=True), **patch, "id": cid}
                    group[i] = type(concept).model_validate(merged)
                    return self.repo.save(spec)
        return None

    def delete_concept(self, project_id: str, cid: str) -> ProjectSpec | None:
        spec = self.repo.get(project_id)
        if not spec:
            return None
        for attr in _CONCEPT_LIST_ATTR.values():
            group = getattr(spec.concepts, attr)
            group[:] = [c for c in group if c.id != cid]
        spec.connections = [c for c in spec.connections if c.source != cid and c.target != cid]
        spec.layout.pop(cid, None)
        return self.repo.save(spec)

    # --- connections -------------------------------------------------------
    def connect(self, project_id: str, source: str, target: str, kind: str = "flow",
                label: str | None = None) -> ProjectSpec | None:
        spec = self.repo.get(project_id)
        if not spec:
            return None
        ids = spec.concepts.all_ids()
        if source not in ids or target not in ids:
            raise ValueError("connection endpoints must be existing concepts")
        spec.connections.append(
            Connection(source=source, target=target, kind=ConnectionKind(kind), label=label)
        )
        return self.repo.save(spec)

    def disconnect(self, project_id: str, connection_id: str) -> ProjectSpec | None:
        spec = self.repo.get(project_id)
        if not spec:
            return None
        spec.connections = [c for c in spec.connections if c.id != connection_id]
        return self.repo.save(spec)

    def set_layout(self, project_id: str, layout: dict[str, dict[str, Any]]) -> ProjectSpec | None:
        spec = self.repo.get(project_id)
        if not spec:
            return None
        for cid, entry in layout.items():
            spec.layout[cid] = LayoutEntry(**entry)
        return self.repo.save(spec)

    def auto_layout(self, project_id: str) -> ProjectSpec | None:
        spec = self.repo.get(project_id)
        if not spec:
            return None
        _layered_layout(spec)
        return self.repo.save(spec)

    # --- validation --------------------------------------------------------
    def validate(self, project_id: str) -> ProjectSpec | None:
        spec = self.repo.get(project_id)
        if not spec:
            return None
        spec.validation = validate_spec(spec)
        return self.repo.save(spec)


# --------------------------------------------------------------------------- #
# Deterministic layered auto-layout (trigger → flow → output), no deps.
# --------------------------------------------------------------------------- #
_COL_ORDER = {
    ConceptType.TRIGGER: 0,
    ConceptType.MANAGER: 1,
    ConceptType.WORKER: 2,
    ConceptType.RULE: 3,
    ConceptType.HUMAN: 4,
    ConceptType.OUTPUT: 5,
    ConceptType.SKILL: 2,
    ConceptType.KNOWLEDGE: 2,
}

_COL_W = 320
_ROW_H = 150


def _layered_layout(spec: ProjectSpec) -> None:
    # Assign a column by longest-path depth from any trigger; fall back to type order.
    adj: dict[str, list[str]] = {cid: [] for cid in spec.concepts.all_ids()}
    for conn in spec.connections:
        if conn.source in adj:
            adj[conn.source].append(conn.target)

    depth: dict[str, int] = {}

    def visit(cid: str, seen: frozenset[str]) -> int:
        if cid in depth:
            return depth[cid]
        if cid in seen:
            return 0
        children = adj.get(cid, [])
        d = 0 if not children else 1 + max(visit(c, seen | {cid}) for c in children)
        return d

    concept_by_id = {c.id: c for attr in _CONCEPT_LIST_ATTR.values() for c in getattr(spec.concepts, attr)}
    for cid, concept in concept_by_id.items():
        base = _COL_ORDER.get(concept.type, 2)
        depth[cid] = base

    columns: dict[int, list[str]] = {}
    for cid, concept in concept_by_id.items():
        col = _COL_ORDER.get(concept.type, 2)
        columns.setdefault(col, []).append(cid)

    for col, members in columns.items():
        for row, cid in enumerate(members):
            existing = spec.layout.get(cid, LayoutEntry())
            spec.layout[cid] = LayoutEntry(
                x=col * _COL_W,
                y=row * _ROW_H,
                collapsed=existing.collapsed,
            )


def new_service(session: Session) -> ProjectService:
    return ProjectService(session)
