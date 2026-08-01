# Sutradhar Studio — Backend

FastAPI + SQLite + Ollama. The natural-language architect, canonical project spec,
validation, and (later) execution + generation engines.

```bash
uv venv .venv && source .venv/bin/activate
uv pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

See [../docs/architecture.md](../docs/architecture.md) and
[../docs/api-contracts.md](../docs/api-contracts.md).
