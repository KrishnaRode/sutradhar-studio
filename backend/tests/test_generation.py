"""Code generation tests — the generated invoice repo must be syntactically valid and
its own smoke test must pass (runtime validation)."""

from __future__ import annotations

from app.generation.generator import build_repo
from app.generation.service import GenerationService
from app.generation.validate import static_validate
from app.projects.service import ProjectService
from app.storage.db import session_scope
from app.templates.catalog import build_template


def _new_invoice_project() -> str:
    with session_scope() as s:
        return ProjectService(s).repo.create(build_template("invoice-approval")).id


async def test_build_repo_is_syntactically_valid():
    spec = build_template("invoice-approval")
    files = await build_repo(spec, default_model="qwen2.5:7b-instruct")
    result = static_validate(files)
    assert result["status"] == "ok", result["issues"]
    # Standalone: nothing imports Sutradhar Studio.
    for path, content in files.items():
        if path.endswith(".py"):
            assert "from app.architect" not in content
    assert "app/main.py" in files
    assert "project.sutradhar.json" in files
    assert any(p.startswith("app/workers/") and p.endswith(".py") for p in files)
    assert any(p.startswith("app/rules/") for p in files)


async def test_generate_and_runtime_validation():
    pid = _new_invoice_project()
    result = await GenerationService().generate(pid, run_smoke=True)
    assert result["static"]["status"] == "ok"
    # The generated repo's own smoke test runs (in a subprocess) and passes.
    assert result["runtime"]["status"] == "ok", result["runtime"].get("output")
    assert result["file_count"] > 15


async def test_zip_export_available_after_generate():
    pid = _new_invoice_project()
    await GenerationService().generate(pid, run_smoke=False)
    data = GenerationService().zip_bytes(pid)
    assert data is not None and data[:2] == b"PK"  # zip magic
