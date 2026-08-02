"""Execution run endpoints: start, list, get, live stream (SSE), human resume."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..config import get_settings
from ..execution.skills import parse_file
from ..runs.service import RunsService

service = RunsService()

project_runs = APIRouter(prefix="/api/projects", tags=["runs"])
runs = APIRouter(prefix="/api/runs", tags=["runs"])


class StartRunRequest(BaseModel):
    mode: str = "simulate"  # simulate | live
    input: dict[str, Any] = {}


class ResumeRequest(BaseModel):
    decision: str = "approve"  # approve | reject
    output: dict[str, Any] | None = None


def _sse(ev: dict) -> str:
    return f"event: {ev['type']}\ndata: {json.dumps(ev)}\n\n"


@project_runs.post("/{project_id}/runs", status_code=201)
async def start_run(project_id: str, req: StartRunRequest) -> dict:
    try:
        run_id = service.create(project_id, req.mode, req.input)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"run_id": run_id}


@project_runs.get("/{project_id}/runs")
async def list_runs(project_id: str) -> dict:
    return {"runs": service.list(project_id)}


@project_runs.post("/{project_id}/uploads")
async def upload_run_file(project_id: str, file: UploadFile = File(...)) -> dict:
    """Accept a real file for a file-upload trigger; parse it into rows for the run input."""
    settings = get_settings()
    uploads = settings.ensure_project_layout(project_id) / "uploads"
    uploads.mkdir(parents=True, exist_ok=True)
    safe_name = (file.filename or "upload.csv").replace("/", "_")
    dest = uploads / f"{uuid4().hex[:8]}_{safe_name}"
    dest.write_bytes(await file.read())
    try:
        parsed = parse_file(dest)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=422, detail=f"Could not parse file: {exc}") from exc
    return {"filename": safe_name, "path": str(dest), **parsed,
            "preview": parsed["rows"][:5]}


@runs.get("/{run_id}")
async def get_run(run_id: str) -> dict:
    data = service.get(run_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return data


@runs.get("/{run_id}/stream")
async def stream_run(run_id: str) -> StreamingResponse:
    async def gen() -> AsyncIterator[str]:
        yield _sse({"type": "open", "payload": {}})
        async for ev in service.stream(run_id):
            yield _sse(ev)

    return StreamingResponse(
        gen(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )


@runs.post("/{run_id}/resume")
async def resume_run(run_id: str, req: ResumeRequest) -> dict:
    ok = service.resume(run_id, {"decision": req.decision, "output": req.output})
    if not ok:
        raise HTTPException(status_code=409, detail="Run is not waiting for a human decision")
    return {"ok": True}
