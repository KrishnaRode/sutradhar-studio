"""Execution engine tests — simulate mode, human pause/resume, expression routing."""

from __future__ import annotations

import pytest

from app.execution.expr import UnresolvedExpression, evaluate
from app.execution.graph import compile_graph
from app.projects.service import ProjectService
from app.runs.service import RunsService
from app.storage.db import session_scope
from app.templates.catalog import build_template


def _new_invoice_project() -> str:
    with session_scope() as s:
        spec = ProjectService(s).repo.create(build_template("invoice-approval"))
        return spec.id


async def _collect(run_id: str):
    return [ev async for ev in RunsService().stream(run_id)]


def test_expression_evaluator():
    assert evaluate("amount > 50000", {"amount": 75000}) is True
    assert evaluate("amount > 50000", {"amount": 10000}) is False
    assert evaluate("status == 'approved'", {"status": "approved"}) is True
    assert evaluate("a < 3 and b", {"a": 1, "b": True}) is True
    with pytest.raises(UnresolvedExpression):
        evaluate("missing > 1", {})


def test_graph_compiles_from_invoice_template():
    spec = build_template("invoice-approval")
    graph = compile_graph(spec)
    # skills/knowledge are attachments, not flow nodes
    assert all(n.type != "skill" for n in graph.nodes.values())
    assert graph.entries  # a trigger entry exists
    assert any(n.type == "human" for n in graph.nodes.values())


async def test_high_amount_pauses_at_human():
    pid = _new_invoice_project()
    run_id = RunsService().create(pid, "simulate", {"amount": 75000})
    events = await _collect(run_id)
    types = [e["type"] for e in events]
    assert "run_started" not in types  # engine emits node/human events, not run_started
    assert "human_requested" in types
    # The run should now be suspended awaiting a human decision.
    assert RunsService().get(run_id)["status"] == "waiting_human"


async def test_resume_completes_run():
    pid = _new_invoice_project()
    svc = RunsService()
    run_id = svc.create(pid, "simulate", {"amount": 75000})
    await _collect(run_id)
    assert svc.resume(run_id, {"decision": "approve"}) is True
    events = await _collect(run_id)
    assert any(e["type"] == "run_completed" for e in events)
    assert svc.get(run_id)["status"] == "completed"


def test_write_output_creates_real_csv(tmp_path, monkeypatch):
    import app.execution.skills as sk

    monkeypatch.setattr(sk, "downloads_dir", lambda: tmp_path)
    info = sk.write_output("csv", {"rows": [{"a": 1, "b": 2}, {"a": 3, "b": 4}]}, "demo", "run12345")
    from pathlib import Path

    p = Path(info["path"])
    assert p.exists() and p.parent == tmp_path
    text = p.read_text()
    assert "a,b" in text and "1,2" in text and "3,4" in text


async def test_low_amount_skips_human():
    pid = _new_invoice_project()
    svc = RunsService()
    run_id = svc.create(pid, "simulate", {"amount": 10000})
    events = await _collect(run_id)
    types = [e["type"] for e in events]
    assert "human_requested" not in types
    assert "run_completed" in types
