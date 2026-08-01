"""Project, concept, connection, layout, validation, version, import/export endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..config import get_settings
from ..projects.service import ProjectService
from ..storage.db import session_scope
from ..templates.catalog import build_template
from .schemas import (
    AddConceptRequest,
    ConnectRequest,
    CreateProjectRequest,
    LayoutRequest,
    UpdateMetaRequest,
)

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _spec_or_404(svc: ProjectService, project_id: str):
    spec = svc.get(project_id)
    if spec is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return spec


@router.get("")
async def list_projects() -> dict:
    with session_scope() as s:
        specs = ProjectService(s).list()
    return {"projects": [_summary(sp) for sp in specs]}


@router.post("", status_code=201)
async def create_project(req: CreateProjectRequest) -> dict:
    with session_scope() as s:
        svc = ProjectService(s)
        if req.template:
            spec = build_template(req.template)
            if req.name:
                spec.meta.name = req.name
            spec = svc.repo.create(spec)
        else:
            spec = svc.create(req.name, req.description, req.requirement)
        get_settings().ensure_project_layout(spec.id)
        return spec.model_dump(mode="json", by_alias=True)


@router.get("/{project_id}")
async def get_project(project_id: str) -> dict:
    with session_scope() as s:
        spec = _spec_or_404(ProjectService(s), project_id)
        return spec.model_dump(mode="json", by_alias=True)


@router.get("/{project_id}/spec")
async def get_portable_spec(project_id: str) -> dict:
    """The portable project.sutradhar.json."""
    with session_scope() as s:
        spec = _spec_or_404(ProjectService(s), project_id)
        return spec.model_dump(mode="json", by_alias=True)


@router.patch("/{project_id}")
async def update_project(project_id: str, req: UpdateMetaRequest) -> dict:
    with session_scope() as s:
        spec = ProjectService(s).update_meta(project_id, **req.model_dump(exclude_none=True))
        if spec is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return spec.model_dump(mode="json", by_alias=True)


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: str) -> None:
    with session_scope() as s:
        if not ProjectService(s).delete(project_id):
            raise HTTPException(status_code=404, detail="Project not found")


@router.post("/import", status_code=201)
async def import_project(data: dict) -> dict:
    with session_scope() as s:
        try:
            spec = ProjectService(s).import_spec(data)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=422, detail=f"Invalid spec: {exc}") from exc
        return spec.model_dump(mode="json", by_alias=True)


# --- concepts & canvas -----------------------------------------------------
@router.post("/{project_id}/concepts")
async def add_concept(project_id: str, req: AddConceptRequest) -> dict:
    payload = {"type": req.type, "name": req.name, **req.payload}
    with session_scope() as s:
        spec = ProjectService(s).add_concept(project_id, payload)
        if spec is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return spec.model_dump(mode="json", by_alias=True)


@router.patch("/{project_id}/concepts/{cid}")
async def update_concept(project_id: str, cid: str, patch: dict) -> dict:
    with session_scope() as s:
        spec = ProjectService(s).update_concept(project_id, cid, patch)
        if spec is None:
            raise HTTPException(status_code=404, detail="Project or concept not found")
        return spec.model_dump(mode="json", by_alias=True)


@router.delete("/{project_id}/concepts/{cid}")
async def delete_concept(project_id: str, cid: str) -> dict:
    with session_scope() as s:
        spec = ProjectService(s).delete_concept(project_id, cid)
        if spec is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return spec.model_dump(mode="json", by_alias=True)


@router.post("/{project_id}/connections")
async def connect(project_id: str, req: ConnectRequest) -> dict:
    with session_scope() as s:
        try:
            spec = ProjectService(s).connect(project_id, req.source, req.target, req.kind, req.label)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if spec is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return spec.model_dump(mode="json", by_alias=True)


@router.delete("/{project_id}/connections/{eid}")
async def disconnect(project_id: str, eid: str) -> dict:
    with session_scope() as s:
        spec = ProjectService(s).disconnect(project_id, eid)
        if spec is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return spec.model_dump(mode="json", by_alias=True)


@router.put("/{project_id}/layout")
async def set_layout(project_id: str, req: LayoutRequest) -> dict:
    with session_scope() as s:
        spec = ProjectService(s).set_layout(project_id, req.layout)
        if spec is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return {"ok": True}


@router.post("/{project_id}/auto-layout")
async def auto_layout(project_id: str) -> dict:
    with session_scope() as s:
        spec = ProjectService(s).auto_layout(project_id)
        if spec is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return spec.model_dump(mode="json", by_alias=True)


# --- validation & versions -------------------------------------------------
@router.post("/{project_id}/validate")
async def validate_project(project_id: str) -> dict:
    with session_scope() as s:
        spec = ProjectService(s).validate(project_id)
        if spec is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return spec.validation.model_dump(mode="json")


@router.post("/{project_id}/versions")
async def snapshot_version(project_id: str, body: dict | None = None) -> dict:
    body = body or {}
    with session_scope() as s:
        svc = ProjectService(s)
        spec = _spec_or_404(svc, project_id)
        number = svc.repo.snapshot(spec, body.get("name", "snapshot"), body.get("notes", ""))
        return {"number": number}


@router.get("/{project_id}/versions")
async def list_versions(project_id: str) -> dict:
    with session_scope() as s:
        rows = ProjectService(s).repo.list_versions(project_id)
        return {"versions": [{"number": r.number, "name": r.name, "notes": r.notes,
                              "parent": r.parent_number, "created_at": r.created_at.isoformat()}
                             for r in rows]}


def _summary(spec) -> dict:
    return {
        "id": spec.id,
        "name": spec.meta.name,
        "slug": spec.meta.slug,
        "description": spec.meta.description,
        "tagline": spec.meta.tagline,
        "concepts": spec.concepts.count(),
        "framework": spec.technology.framework.value,
        "output_profile": spec.technology.output_profile.value,
        "validation": spec.validation.status,
        "updated_at": spec.meta.updated_at,
    }
