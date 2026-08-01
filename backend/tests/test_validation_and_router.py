"""Validator + model router unit tests (no Ollama required)."""

from __future__ import annotations

from app.models.spec import Connection, Output, ProjectSpec, Trigger, Worker
from app.providers.ollama import _extract_json
from app.providers.router import ModelRouter
from app.providers.ollama import OllamaModel
from app.models.enums import TaskCategory
from app.validation.validator import validate_spec


def test_orphan_output_is_error():
    spec = ProjectSpec()
    out = Output(name="result").with_defaults()
    spec.concepts.outputs.append(out)
    result = validate_spec(spec)
    assert result.status == "errors"
    assert any(i.code == "orphan_output" for i in result.issues)


def test_connected_trigger_output_ok():
    spec = ProjectSpec()
    t = Trigger(name="start").with_defaults()
    w = Worker(name="do").with_defaults()
    o = Output(name="result").with_defaults()
    spec.concepts.triggers.append(t)
    spec.concepts.workers.append(w)
    spec.concepts.outputs.append(o)
    spec.connections += [
        Connection(source=t.id, target=w.id),
        Connection(source=w.id, target=o.id),
    ]
    result = validate_spec(spec)
    assert result.status in ("ok", "warnings")
    assert not any(i.code == "orphan_output" for i in result.issues)


def test_router_prefers_installed_model():
    installed = [
        OllamaModel(name="qwen2.5:7b-instruct", size=4_700_000_000),
        OllamaModel(name="llama3.2:3b", size=2_000_000_000),
    ]
    r = ModelRouter(installed)
    choice = r.resolve(TaskCategory.STRUCTURED_EXTRACTION)
    assert choice.model == "qwen2.5:7b-instruct"


def test_router_no_models():
    r = ModelRouter([])
    assert r.resolve(TaskCategory.FAST_CHAT).model is None


def test_extract_json_tolerant():
    assert _extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert _extract_json('Here is the result: {"b": 2} thanks') == {"b": 2}
