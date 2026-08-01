"""Template catalog endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..config import get_settings
from ..projects.service import ProjectService
from ..storage.db import session_scope
from ..templates.catalog import TEMPLATE_CATALOG, build_template

router = APIRouter(prefix="/api/templates", tags=["templates"])


@router.get("")
async def list_templates() -> dict:
    return {"templates": TEMPLATE_CATALOG}


@router.post("/{key}/instantiate", status_code=201)
async def instantiate(key: str) -> dict:
    try:
        spec = build_template(key)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    with session_scope() as s:
        spec = ProjectService(s).repo.create(spec)
        get_settings().ensure_project_layout(spec.id)
        return spec.model_dump(mode="json", by_alias=True)
