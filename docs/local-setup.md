# Local Setup

## Prerequisites

- **Python 3.11+** (tested on 3.14)
- **Node 18+** (tested on 25)
- **[Ollama](https://ollama.com)** installed and running (`ollama serve`)
- At least one architect-capable model pulled:
  ```bash
  ollama pull qwen2.5:7b-instruct   # 16 GB RAM default
  # bigger machines:
  # ollama pull qwen3:8b   ollama pull qwen3:14b   ollama pull qwen3:30b
  ```

## One-shot

```bash
make setup   # backend venv (uv) + frontend deps
make dev     # backend :8000 + frontend :3000
```

Open <http://localhost:3000>.

## Manual

**Backend**
```bash
cd backend
uv venv && source .venv/bin/activate      # or: python3 -m venv .venv && source .venv/bin/activate
uv pip install -e ".[dev]"                # or: pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

**Frontend**
```bash
cd frontend
npm install
npm run dev
```

## Data location

Everything lives under `~/.sutradhar/` (override with `SUTRADHAR_HOME`):

```
~/.sutradhar/
├── sutradhar.db        # SQLite system of record (WAL)
├── config/  cache/  templates/  vectors/  libraries/
└── projects/<id>/{uploads,workspace,generated,exports,runs,project.sutradhar.json}
```

Delete `~/.sutradhar/` to reset to a clean state.

## Chroma (optional)

Semantic retrieval is lazy: Sutradhar runs fully without Chroma installed. To enable:
```bash
uv pip install "chromadb>=0.5"
```
On very new Python versions Chroma wheels may lag — this is why it is optional.

## Environment

Copy `backend/.env.example` → `backend/.env` to override defaults:

```
SUTRADHAR_HOME=~/.sutradhar
OLLAMA_BASE_URL=http://localhost:11434
SUTRADHAR_CORS_ORIGINS=http://localhost:3000
```
