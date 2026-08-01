"""Static + runtime validation of a generated repository.

Static: parse every generated ``.py`` (AST) and the portable JSON. Runtime: run the
generated smoke test in a subprocess against the written files. "Validation succeeded" is
only reported when these checks actually ran.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path


def static_validate(files: dict[str, str]) -> dict:
    issues: list[dict] = []
    checked = 0
    for path, content in files.items():
        if path.endswith(".py"):
            checked += 1
            try:
                ast.parse(content, filename=path)
            except SyntaxError as exc:
                issues.append({"phase": "static", "file": path,
                               "message": f"syntax error: {exc.msg} (line {exc.lineno})"})
        elif path.endswith(".json"):
            try:
                json.loads(content)
            except json.JSONDecodeError as exc:
                issues.append({"phase": "static", "file": path, "message": f"invalid JSON: {exc}"})
    status = "errors" if issues else "ok"
    return {"phase": "static", "status": status, "files_checked": checked, "issues": issues}


def runtime_validate(project_root: Path, timeout: int = 120) -> dict:
    """Run the generated smoke test using the current interpreter (deps overlap)."""
    test_file = project_root / "tests" / "test_smoke.py"
    if not test_file.exists():
        return {"phase": "runtime", "status": "skipped", "issues": [],
                "output": "no smoke test generated"}
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "tests/test_smoke.py"],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"phase": "runtime", "status": "errors", "issues": [{"message": "smoke test timed out"}],
                "output": ""}
    except Exception as exc:  # noqa: BLE001
        return {"phase": "runtime", "status": "errors", "issues": [{"message": str(exc)}], "output": ""}

    tail = (proc.stdout + proc.stderr).strip().splitlines()[-12:]
    status = "ok" if proc.returncode == 0 else "errors"
    issues = [] if status == "ok" else [{"phase": "runtime", "message": "smoke test failed"}]
    return {"phase": "runtime", "status": status, "issues": issues, "output": "\n".join(tail)}
