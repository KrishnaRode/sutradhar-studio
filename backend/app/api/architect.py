"""Architect endpoints: run/stream the pipeline (SSE), job status, clarifications, NL modify."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from ..architect import prompts, runner
from ..models.enums import TaskCategory
from ..projects.service import ProjectService
from ..providers.ollama import OllamaClient, OllamaError
from ..providers.router import ModelRouter
from ..settings.service import SettingsService
from ..storage.db import session_scope
from ..storage.orm import ArchitectJobRow, ClarificationRow
from .schemas import AnswerRequest, ModifyRequest

router = APIRouter(prefix="/api/projects", tags=["architect"])


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.get("/{project_id}/architect/stream")
async def architect_stream(project_id: str, restart: bool = False) -> StreamingResponse:
    async def gen() -> AsyncIterator[str]:
        yield _sse("open", {"stages": [{"key": key, "label": label} for key, label in _stage_labels()]})
        try:
            # Tail the background runner: attaches to an in-progress run (reload-safe),
            # or starts one. `restart=1` forces a fresh run (the Re-run button).
            async for evt in runner.tail(project_id, restart_run=restart):
                yield _sse(evt["event"], evt["data"])
        except Exception as exc:  # noqa: BLE001
            yield _sse("error", {"message": f"Unexpected failure: {exc}"})

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )


@router.get("/{project_id}/architect/status")
async def architect_status(project_id: str) -> dict:
    return {"running": runner.is_running(project_id)}


@router.get("/{project_id}/architect/job")
async def architect_job(project_id: str) -> dict:
    with session_scope() as s:
        row = (
            s.query(ArchitectJobRow)
            .filter(ArchitectJobRow.project_id == project_id)
            .order_by(ArchitectJobRow.created_at.desc())
            .first()
        )
        if not row:
            return {"status": "none", "stages": []}
        return {"id": row.id, "status": row.status, "stage": row.stage,
                "stages": row.stages_json, "error": row.error}


@router.get("/{project_id}/clarifications")
async def clarifications(project_id: str) -> dict:
    with session_scope() as s:
        rows = (
            s.query(ClarificationRow)
            .filter(ClarificationRow.project_id == project_id)
            .order_by(ClarificationRow.created_at.asc())
            .all()
        )
        return {"clarifications": [
            {"id": r.id, "question": r.question, "options": r.options_json,
             "priority": r.priority, "affects": r.affects, "answer": r.answer}
            for r in rows
        ]}


@router.post("/{project_id}/clarifications/{qid}/answer")
async def answer_clarification(project_id: str, qid: str, req: AnswerRequest) -> dict:
    with session_scope() as s:
        row = s.get(ClarificationRow, qid)
        if not row or row.project_id != project_id:
            raise HTTPException(status_code=404, detail="Clarification not found")
        row.answer = req.answer
        # Record the answer as a decision on the spec so feedback never disappears.
        svc = ProjectService(s)
        spec = svc.get(project_id)
        if spec is not None:
            from ..models.spec import Decision

            spec.decisions.append(Decision(topic="Clarification", decision=req.answer, reason=row.question))
            svc.save(spec)
    return {"ok": True}


@router.post("/{project_id}/architect/modify")
async def modify(project_id: str, req: ModifyRequest) -> dict:
    with session_scope() as s:
        overrides = SettingsService(s).model_overrides()
        svc = ProjectService(s)
        spec = svc.get(project_id)
        if spec is None:
            raise HTTPException(status_code=404, detail="Project not found")

    mr = await ModelRouter.load(overrides)
    model = mr.resolve(TaskCategory.FAST_CHAT).model
    if not model:
        raise HTTPException(status_code=503, detail="No Ollama model available.")

    summary = _spec_summary(spec)
    try:
        result = await OllamaClient().generate_json(
            model, prompts.modify_prompt(summary, req.instruction), system=prompts.SYSTEM_FAST
        )
    except OllamaError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    ops = result.get("operations", []) if isinstance(result, dict) else []
    applied = _apply_ops(project_id, ops)
    with session_scope() as s:
        spec = ProjectService(s).get(project_id)
    return {"applied": applied, "spec": spec.model_dump(mode="json", by_alias=True)}


# --------------------------------------------------------------------------- #
def _apply_ops(project_id: str, ops: list[dict[str, Any]]) -> list[str]:
    applied: list[str] = []
    with session_scope() as s:
        svc = ProjectService(s)
        spec = svc.get(project_id)
        if spec is None:
            return applied
        name_to_id = {c.name.lower(): c.id for attr in
                      ("managers", "workers", "skills", "knowledge", "rules", "humans", "triggers", "outputs")
                      for c in getattr(spec.concepts, attr)}
        for op in ops:
            kind = op.get("op")
            try:
                if kind == "add_concept":
                    payload = {"type": op.get("concept_type", "worker"), "name": op.get("name", "new"),
                               **op.get("fields", {})}
                    spec = svc.add_concept(project_id, payload) or spec
                    applied.append(f"add {op.get('name')}")
                elif kind == "remove_concept":
                    cid = name_to_id.get(str(op.get("name", "")).lower())
                    if cid:
                        spec = svc.delete_concept(project_id, cid) or spec
                        applied.append(f"remove {op.get('name')}")
                elif kind == "connect":
                    src = name_to_id.get(str(op.get("source", "")).lower())
                    tgt = name_to_id.get(str(op.get("target", "")).lower())
                    if src and tgt:
                        spec = svc.connect(project_id, src, tgt, op.get("kind", "flow")) or spec
                        applied.append(f"connect {op.get('source')}→{op.get('target')}")
                elif kind == "update_concept":
                    cid = name_to_id.get(str(op.get("name", "")).lower())
                    if cid:
                        spec = svc.update_concept(project_id, cid, op.get("fields", {})) or spec
                        applied.append(f"update {op.get('name')}")
            except Exception:  # noqa: BLE001
                continue
        # Refresh name map after adds.
        svc.auto_layout(project_id)
    return applied


def _spec_summary(spec) -> dict[str, Any]:
    return {
        "workers": [w.name for w in spec.concepts.workers],
        "skills": [s.name for s in spec.concepts.skills],
        "rules": [r.name for r in spec.concepts.rules],
        "humans": [h.name for h in spec.concepts.humans],
        "triggers": [t.name for t in spec.concepts.triggers],
        "outputs": [o.name for o in spec.concepts.outputs],
        "connections": [{"source": _name(spec, c.source), "target": _name(spec, c.target)}
                        for c in spec.connections],
    }


def _name(spec, cid: str) -> str:
    c = spec.concepts.by_id(cid)
    return c.name if c else cid


def _stage_labels():
    from ..architect.pipeline import STAGES

    return STAGES
