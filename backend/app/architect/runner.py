"""Background runner for the architect pipeline.

Decouples pipeline execution from the SSE connection: the pipeline runs as an asyncio
task that survives client disconnects, buffering its events in memory. A stream request
*tails* that buffer (replaying from the start), so reloading the page **reattaches** to
the in-progress run instead of restarting it. A ``restart`` forces a fresh run.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any

from .pipeline import ArchitectPipeline

_TERMINAL = {"done", "error"}
# project_id -> {"events": [...], "status": "running|done|error", "task": Task, "job_id": str|None}
_RUNS: dict[str, dict[str, Any]] = {}


async def _drive(project_id: str) -> None:
    entry = _RUNS[project_id]
    pipeline = ArchitectPipeline(project_id)
    entry["job_id"] = pipeline.job_id
    try:
        async for evt in pipeline.run():
            entry["events"].append(evt)
            if evt["event"] in _TERMINAL:
                entry["status"] = evt["event"]
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # noqa: BLE001
        entry["events"].append({"event": "error", "data": {"message": f"Pipeline failed: {exc}"}})
        entry["status"] = "error"
    finally:
        if entry["status"] == "running":
            entry["status"] = "done"


def is_running(project_id: str) -> bool:
    entry = _RUNS.get(project_id)
    return bool(entry and entry["status"] == "running")


def ensure_running(project_id: str) -> None:
    """Start a run if none is active; otherwise leave the in-progress one alone."""
    entry = _RUNS.get(project_id)
    if entry and entry["status"] == "running":
        return
    if entry and entry["status"] in _TERMINAL and entry["events"]:
        return  # keep the completed run so a reopened page can replay it
    _start(project_id)


def restart(project_id: str) -> None:
    entry = _RUNS.get(project_id)
    if entry and entry.get("task") and not entry["task"].done():
        entry["task"].cancel()
    _start(project_id)


def _start(project_id: str) -> None:
    entry: dict[str, Any] = {"events": [], "status": "running", "task": None, "job_id": None}
    _RUNS[project_id] = entry
    entry["task"] = asyncio.create_task(_drive(project_id))


async def tail(project_id: str, restart_run: bool = False) -> AsyncIterator[dict]:
    if restart_run:
        restart(project_id)
    else:
        ensure_running(project_id)
    entry = _RUNS[project_id]
    idx = 0
    while True:
        while idx < len(entry["events"]):
            yield entry["events"][idx]
            idx += 1
        if entry["status"] != "running" and idx >= len(entry["events"]):
            break
        await asyncio.sleep(0.3)
