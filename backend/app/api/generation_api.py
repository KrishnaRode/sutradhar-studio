"""Code generation + export endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from ..generation.service import GenerationService

router = APIRouter(prefix="/api/projects", tags=["generation"])
service = GenerationService()


@router.post("/{project_id}/generate")
async def generate(project_id: str, smoke: bool = Query(True)) -> dict:
    try:
        return await service.generate(project_id, run_smoke=smoke)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{project_id}/generated")
async def get_manifest(project_id: str) -> dict:
    data = service.manifest(project_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Nothing generated yet")
    return data


@router.get("/{project_id}/generated/file")
async def get_file(project_id: str, path: str = Query(...)) -> dict:
    content = service.read_file(project_id, path)
    if content is None:
        raise HTTPException(status_code=404, detail="File not found")
    return {"path": path, "content": content}


@router.get("/{project_id}/export/zip")
async def export_zip(project_id: str) -> Response:
    data = service.zip_bytes(project_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Generate the project first")
    slug = service._slug(project_id)
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{slug}.zip"'},
    )
