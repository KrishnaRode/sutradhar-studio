"""Execution run endpoints: start, list, get, live stream (SSE), human resume."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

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
