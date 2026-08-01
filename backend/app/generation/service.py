"""Generation service — build, write, validate, and expose the generated repository."""

from __future__ import annotations

import io
import shutil
import zipfile
from pathlib import Path
from typing import Any

from ..config import get_settings
from ..projects.service import ProjectService
from ..storage.db import session_scope
from .generator import build_repo
from .validate import runtime_validate, static_validate


class GenerationService:
    def _generated_dir(self, project_id: str) -> Path:
        get_settings().ensure_project_layout(project_id)
        return get_settings().project_dir(project_id) / "generated"

    async def generate(self, project_id: str, run_smoke: bool = True) -> dict[str, Any]:
        with session_scope() as s:
            spec = ProjectService(s).get(project_id)
        if spec is None:
            raise ValueError("Project not found")

        files = await build_repo(spec)
        static = static_validate(files)

        root = self._generated_dir(project_id)
        if root.exists():
            shutil.rmtree(root)
        root.mkdir(parents=True, exist_ok=True)
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

        runtime = (
            runtime_validate(root)
            if run_smoke and static["status"] == "ok"
            else {"phase": "runtime", "status": "skipped", "issues": [], "output": ""}
        )

        overall = "ok"
        if static["status"] == "errors" or runtime["status"] == "errors":
            overall = "errors"

        return {
            "status": overall,
            "file_count": len(files),
            "static": static,
            "runtime": runtime,
            "manifest": self._manifest(root),
        }

    def manifest(self, project_id: str) -> dict[str, Any] | None:
        root = self._generated_dir(project_id)
        if not root.exists() or not any(root.iterdir()):
            return None
        return {"manifest": self._manifest(root)}

    def read_file(self, project_id: str, rel_path: str) -> str | None:
        root = self._generated_dir(project_id).resolve()
        target = (root / rel_path).resolve()
        # Prevent path traversal outside the generated dir.
        if not str(target).startswith(str(root)) or not target.is_file():
            return None
        return target.read_text(encoding="utf-8")

    def zip_bytes(self, project_id: str) -> bytes | None:
        root = self._generated_dir(project_id)
        if not root.exists() or not any(root.iterdir()):
            return None
        buf = io.BytesIO()
        slug = self._slug(project_id)
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(root.rglob("*")):
                if path.is_file():
                    zf.write(path, arcname=f"{slug}/{path.relative_to(root)}")
        return buf.getvalue()

    # --- helpers -----------------------------------------------------------
    def _manifest(self, root: Path) -> list[dict[str, Any]]:
        entries = []
        for path in sorted(root.rglob("*")):
            if path.is_file():
                entries.append({
                    "path": str(path.relative_to(root)),
                    "size": path.stat().st_size,
                })
        return entries

    def _slug(self, project_id: str) -> str:
        with session_scope() as s:
            spec = ProjectService(s).get(project_id)
        return spec.meta.slug if spec else "project"
