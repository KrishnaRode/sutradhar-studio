"""Repository: the only place that maps ProjectRow <-> ProjectSpec."""

from __future__ import annotations

import re
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.spec import ProjectSpec
from ..storage.orm import ProjectRow, VersionRow


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "project"


class ProjectRepository:
    def __init__(self, session: Session):
        self.session = session

    # --- reads -------------------------------------------------------------
    def list(self) -> list[ProjectSpec]:
        rows = self.session.execute(select(ProjectRow).order_by(ProjectRow.updated_at.desc())).scalars()
        return [self._to_spec(r) for r in rows]

    def get(self, project_id: str) -> ProjectSpec | None:
        row = self.session.get(ProjectRow, project_id)
        return self._to_spec(row) if row else None

    def get_row(self, project_id: str) -> ProjectRow | None:
        return self.session.get(ProjectRow, project_id)

    # --- writes ------------------------------------------------------------
    def create(self, spec: ProjectSpec) -> ProjectSpec:
        row = ProjectRow(
            id=spec.id,
            name=spec.meta.name,
            slug=spec.meta.slug,
            description=spec.meta.description,
            tagline=spec.meta.tagline,
            output_profile=spec.technology.output_profile.value,
            framework=spec.technology.framework.value,
            spec_json=spec.model_dump(mode="json", by_alias=True),
        )
        self.session.add(row)
        self.session.flush()
        return spec

    def save(self, spec: ProjectSpec) -> ProjectSpec:
        row = self.session.get(ProjectRow, spec.id)
        if row is None:
            return self.create(spec)
        spec.touch()
        row.name = spec.meta.name
        row.slug = spec.meta.slug
        row.description = spec.meta.description
        row.tagline = spec.meta.tagline
        row.output_profile = spec.technology.output_profile.value
        row.framework = spec.technology.framework.value
        row.spec_json = spec.model_dump(mode="json", by_alias=True)
        self.session.flush()
        return spec

    def delete(self, project_id: str) -> bool:
        row = self.session.get(ProjectRow, project_id)
        if not row:
            return False
        self.session.delete(row)
        return True

    # --- versions ----------------------------------------------------------
    def snapshot(self, spec: ProjectSpec, name: str, notes: str = "") -> int:
        existing = self.session.execute(
            select(VersionRow.number)
            .where(VersionRow.project_id == spec.id)
            .order_by(VersionRow.number.desc())
        ).scalars().first()
        number = (existing or 0) + 1
        parent = existing
        self.session.add(
            VersionRow(
                id=str(uuid4()),
                project_id=spec.id,
                number=number,
                name=name,
                notes=notes,
                parent_number=parent,
                spec_json=spec.model_dump(mode="json", by_alias=True),
            )
        )
        spec.version.number = number
        spec.version.name = name
        spec.version.parent = parent
        self.save(spec)
        return number

    def list_versions(self, project_id: str) -> list[VersionRow]:
        return list(
            self.session.execute(
                select(VersionRow)
                .where(VersionRow.project_id == project_id)
                .order_by(VersionRow.number.desc())
            ).scalars()
        )

    def _to_spec(self, row: ProjectRow) -> ProjectSpec:
        return ProjectSpec.model_validate(row.spec_json)
