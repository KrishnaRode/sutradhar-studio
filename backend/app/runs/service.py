"""Runs service — bridges the execution engine to persistence and streaming."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from ..execution.engine import ExecutionEngine, new_state
from ..execution.graph import compile_graph
from ..projects.service import ProjectService
from ..providers.router import ModelRouter
from ..settings.service import SettingsService
from ..storage.db import session_scope
from ..storage.orm import RunEventRow, RunRow

TERMINAL = {"run_completed": "completed", "run_failed": "failed", "human_requested": "waiting_human"}


class RunsService:
    def create(self, project_id: str, mode: str, trigger_input: dict[str, Any]) -> str:
        run_id = str(uuid4())
        with session_scope() as s:
            spec = ProjectService(s).get(project_id)
            if spec is None:
                raise ValueError("Project not found")
            graph = compile_graph(spec)
            state = new_state(trigger_input, graph.entries)
            s.add(RunRow(id=run_id, project_id=project_id, status="pending", mode=mode,
                         trigger_input=trigger_input, state_json=state))
        return run_id

    def list(self, project_id: str) -> list[dict]:
        with session_scope() as s:
            rows = (
                s.query(RunRow).filter(RunRow.project_id == project_id)
                .order_by(RunRow.started_at.desc()).limit(50).all()
            )
            return [self._summary(r) for r in rows]

    def get(self, run_id: str) -> dict | None:
        with session_scope() as s:
            row = s.get(RunRow, run_id)
            if not row:
                return None
            events = (
                s.query(RunEventRow).filter(RunEventRow.run_id == run_id)
                .order_by(RunEventRow.seq.asc()).all()
            )
            return {**self._summary(row), "result": row.result_json,
                    "events": [self._event_dict(e) for e in events]}

    def resume(self, run_id: str, decision: dict[str, Any]) -> bool:
        with session_scope() as s:
            row = s.get(RunRow, run_id)
            if not row or row.status != "waiting_human":
                return False
            state = dict(row.state_json)
            state["_resume_decision"] = decision
            row.state_json = state
            row.status = "pending"
        return True

    async def stream(self, run_id: str) -> AsyncIterator[dict]:
        """Execute (or continue) the run, persisting and yielding each event."""
        with session_scope() as s:
            row = s.get(RunRow, run_id)
            if not row:
                yield {"type": "run_failed", "label": "Run not found", "payload": {}}
                return
            project_id = row.project_id
            mode = row.mode
            state = dict(row.state_json)
            seq = s.query(RunEventRow).filter(RunEventRow.run_id == run_id).count()

        resume_decision = state.pop("_resume_decision", None)

        with session_scope() as s:
            spec = ProjectService(s).get(project_id)
            overrides = SettingsService(s).model_overrides()
        if spec is None:
            yield {"type": "run_failed", "label": "Project not found", "payload": {}}
            return

        graph = compile_graph(spec)
        router = await ModelRouter.load(overrides) if mode == "live" else None
        engine = ExecutionEngine(graph, mode=mode, router=router,
                                 project_slug=spec.meta.slug, run_id=run_id)

        self._set_status(run_id, "running")
        terminal_status = "completed"
        result: dict = {}
        files: list = []
        try:
            async for ev in engine.run(state, resume_decision=resume_decision):
                seq += 1
                self._persist_event(run_id, seq, ev)
                if ev["type"] in TERMINAL:
                    terminal_status = TERMINAL[ev["type"]]
                    result = ev.get("payload", {}).get("result", {}) or {}
                    files = ev.get("payload", {}).get("files", []) or []
                yield ev
        except Exception as exc:  # noqa: BLE001
            seq += 1
            fail = {"type": "run_failed", "concept_id": None, "label": f"Engine error: {exc}", "payload": {}}
            self._persist_event(run_id, seq, fail)
            terminal_status = "failed"
            yield fail

        self._finalize(run_id, terminal_status, state, result, files)

    # --- persistence -------------------------------------------------------
    def _persist_event(self, run_id: str, seq: int, ev: dict) -> None:
        with session_scope() as s:
            s.add(RunEventRow(
                id=str(uuid4()), run_id=run_id, seq=seq, type=ev["type"],
                concept_id=ev.get("concept_id"), label=ev.get("label", ""),
                payload_json=ev.get("payload", {}),
            ))

    def _set_status(self, run_id: str, status: str) -> None:
        with session_scope() as s:
            row = s.get(RunRow, run_id)
            if row:
                row.status = status

    def _finalize(self, run_id: str, status: str, state: dict, result: dict, files: list | None = None) -> None:
        with session_scope() as s:
            row = s.get(RunRow, run_id)
            if not row:
                return
            row.status = status
            row.state_json = state
            row.tokens = state.get("tokens", 0)
            if result or files:
                row.result_json = {**(result or {}), "__files__": files or state.get("files_written", [])}
            if status in ("completed", "failed"):
                row.ended_at = datetime.now(UTC)

    def _summary(self, row: RunRow) -> dict:
        return {
            "id": row.id, "project_id": row.project_id, "status": row.status,
            "mode": row.mode, "tokens": row.tokens, "trigger_input": row.trigger_input,
            "started_at": row.started_at.isoformat() if row.started_at else None,
            "ended_at": row.ended_at.isoformat() if row.ended_at else None,
        }

    def _event_dict(self, e: RunEventRow) -> dict:
        return {"seq": e.seq, "type": e.type, "concept_id": e.concept_id,
                "label": e.label, "payload": e.payload_json, "ts": e.ts.isoformat()}
