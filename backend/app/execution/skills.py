"""Real, safe side-effects for live execution.

In **live** mode, reaching a file/CSV/JSON Output actually writes a file to the user's
Downloads folder, and a small set of built-in skills perform real work. In **simulate**
mode nothing here runs — skills are only logged. Writes are confined to Downloads (a safe,
expected destination) or the project workspace; nothing else on disk is touched.
"""

from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import Any

_EXT = {"csv": "csv", "xlsx": "csv", "json": "json", "markdown": "md",
        "docx": "md", "file": "txt", "pdf": "txt"}


def downloads_dir() -> Path:
    d = Path.home() / "Downloads"
    d.mkdir(parents=True, exist_ok=True)
    return d


def parse_file(path: Path, max_rows: int = 2000) -> dict[str, Any]:
    """Parse an uploaded file into rows the workflow can process.

    Tabular files (CSV/TSV/JSON) become many rows; document files (PDF/TXT/MD/DOCX)
    become a single row ``{source, text}`` — one document per file, suited to per-item
    scoring (resumes, contracts, tickets).
    """
    suffix = path.suffix.lower()
    if suffix in (".csv", ".tsv"):
        delim = "\t" if suffix == ".tsv" else ","
        with path.open(newline="", encoding="utf-8", errors="replace") as fh:
            reader = csv.DictReader(fh, delimiter=delim)
            rows = [
                {k: _coerce(v) for k, v in dict(r).items()}
                for _, r in zip(range(max_rows), reader, strict=False)
            ]
    elif suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        rows = data if isinstance(data, list) else data.get("rows", [data])
        rows = [r if isinstance(r, dict) else {"value": r} for r in rows[:max_rows]]
    elif suffix in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"):
        # Image → one row carrying the on-disk path; a vision worker reads it at run time.
        rows = [{"source": path.name.split("_", 1)[-1], "image_path": str(path)}]
    else:  # pdf / txt / md / docx → one document row
        rows = [{"source": path.name.split("_", 1)[-1], "text": _extract_text(path)}]
    columns: list[str] = []
    for r in rows:
        for k in r:
            if k not in columns:
                columns.append(k)
    return {"rows": rows, "columns": columns, "count": len(rows)}


def _extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            return "\n".join((page.extract_text() or "") for page in reader.pages)[:60_000]
        except Exception as exc:  # noqa: BLE001
            return f"[could not read PDF: {exc}]"
    return path.read_text(encoding="utf-8", errors="replace")[:60_000]


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (text or "output").lower()).strip("-") or "output"


def write_output(fmt: str, ctx: dict[str, Any], slug: str, run_id: str) -> dict[str, Any]:
    """Write the workflow result to ~/Downloads and return the absolute path + size."""
    ext = _EXT.get(fmt, "json")
    name = f"sutradhar_{_slugify(slug)}_{run_id[:8]}.{ext}"
    path = downloads_dir() / name

    rows = ctx.get("rows")
    if fmt in ("csv", "xlsx"):
        if isinstance(rows, list) and rows:
            # Drop internal/verbose columns from the exported table.
            clean = [{k: v for k, v in r.items() if k not in ("image_path", "text")}
                     if isinstance(r, dict) else r for r in rows]
            content = _to_csv(clean)
        else:
            content = _to_csv([_scalars(ctx)])
    elif fmt in ("markdown", "docx"):
        content = _to_markdown(ctx)
    elif fmt in ("file", "pdf"):
        content = _to_text(ctx)
    else:  # json and anything else
        content = json.dumps(_jsonable(ctx), indent=2, default=str)

    path.write_text(content, encoding="utf-8")
    return {"path": str(path), "bytes": len(content.encode("utf-8")), "format": fmt}


def execute_skill(skill: dict[str, Any], ctx: dict[str, Any]) -> dict[str, Any]:
    """Run a built-in skill for real (live mode). Unknown skills return a clear note."""
    text = f"{skill.get('name', '')} {skill.get('capability', '')}".lower()
    try:
        if _match(text, ("read", "parse", "load", "ingest")) and _match(text, ("file", "csv", "pdf", "doc")):
            src = ctx.get("path") or ctx.get("file") or ctx.get("input_path")
            if src and Path(src).expanduser().is_file():
                data = Path(src).expanduser().read_text(encoding="utf-8", errors="replace")[:100_000]
                return {"read": src, "chars": len(data)}
            return {"note": "no input file path provided in the run input (pass {\"path\": \"...\"})"}
        if _match(text, ("calc", "sum", "stat", "compute", "average", "mean")):
            nums = [v for v in ctx.values() if isinstance(v, (int, float)) and not isinstance(v, bool)]
            return {"count": len(nums), "sum": sum(nums), "mean": (sum(nums) / len(nums)) if nums else None}
        # write-type skills defer to the Output node, which performs the real write.
        if _match(text, ("write", "save", "store", "export", "persist", "download")):
            return {"note": "write performed at the Output destination"}
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}
    return {"note": "no built-in implementation — simulated"}


# --------------------------------------------------------------------------- #
def _coerce(v: Any) -> Any:
    """Turn numeric-looking CSV strings into int/float so workers can compute on them."""
    if not isinstance(v, str):
        return v
    s = v.strip()
    if not s:
        return v
    try:
        return int(s)
    except ValueError:
        try:
            return float(s)
        except ValueError:
            return v


def _match(text: str, keys: tuple[str, ...]) -> bool:
    return any(k in text for k in keys)


def _scalars(ctx: dict) -> dict:
    return {k: v for k, v in ctx.items() if isinstance(v, (str, int, float, bool))}


def _jsonable(ctx: dict) -> dict:
    out = {}
    for k, v in ctx.items():
        out[k] = v if isinstance(v, (str, int, float, bool, list, dict, type(None))) else str(v)
    return out


def _to_csv(rows: list[dict]) -> str:
    rows = [r if isinstance(r, dict) else {"value": r} for r in rows] or [{}]
    fields: list[str] = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields or ["value"])
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in fields})
    return buf.getvalue()


def _to_markdown(ctx: dict) -> str:
    lines = ["# Workflow output", ""]
    for k, v in ctx.items():
        lines.append(f"- **{k}**: {v}")
    return "\n".join(lines) + "\n"


def _to_text(ctx: dict) -> str:
    return "\n".join(f"{k}: {v}" for k, v in ctx.items()) + "\n"
