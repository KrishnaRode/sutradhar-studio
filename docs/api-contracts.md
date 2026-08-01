# API Contracts

Base URL: `http://localhost:8000/api`. JSON in/out. SSE for streaming stages.
Full interactive schema at `/docs` (FastAPI OpenAPI).

## System / providers

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | liveness + version + db status |
| GET | `/api/providers/ollama/status` | installed? running? base_url, version |
| GET | `/api/providers/ollama/models` | installed models w/ size, family, param count |
| GET | `/api/providers/hardware` | total RAM, recommended profile + model tier |
| GET | `/api/providers/router` | current task→model routing table |
| POST | `/api/providers/ollama/generate` | passthrough generate (debug), non-streaming |

## Settings

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/settings` | all settings (model config, theme, privacy, panels) |
| PUT | `/api/settings` | patch settings |
| PUT | `/api/settings/models` | set per-task model routing |

## Projects

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/projects` | list |
| POST | `/api/projects` | create (blank or from template) |
| GET | `/api/projects/{id}` | full canonical spec |
| PATCH | `/api/projects/{id}` | update meta |
| DELETE | `/api/projects/{id}` | delete |
| GET | `/api/projects/{id}/spec` | portable `project.sutradhar.json` |
| POST | `/api/projects/import` | import portable JSON |

## Concepts & canvas

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/projects/{id}/concepts` | add a concept |
| PATCH | `/api/projects/{id}/concepts/{cid}` | edit a concept (inspector) |
| DELETE | `/api/projects/{id}/concepts/{cid}` | remove |
| POST | `/api/projects/{id}/connections` | connect two concepts |
| DELETE | `/api/projects/{id}/connections/{eid}` | disconnect |
| PUT | `/api/projects/{id}/layout` | persist canvas positions (debounced) |

## Architect (the heart)

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/projects/{id}/architect/run` | start staged pipeline from `requirement.raw` |
| GET | `/api/projects/{id}/architect/stream` | **SSE**: per-stage events (stage start/complete, partial concepts, insights) |
| GET | `/api/projects/{id}/architect/job` | latest job status + all stage outputs |
| POST | `/api/projects/{id}/architect/modify` | natural-language edit ("add a human approval before ERP update") |
| GET | `/api/projects/{id}/clarifications` | pending contextual questions |
| POST | `/api/projects/{id}/clarifications/{qid}/answer` | answer → mutate spec |

## Validation

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/projects/{id}/validate` | run architecture validation |
| GET | `/api/projects/{id}/validation` | latest result |

## Templates

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/templates` | built-in template catalog |
| POST | `/api/templates/{key}/instantiate` | create a project from a template |

## SSE event shape

```jsonc
event: stage
data: { "stage": "decompose", "status": "running|done", "ms": 812,
        "output": { ... }, "insight": "Identified 6 responsibilities" }

event: concept
data: { "op": "add", "concept": { "type": "worker", ... } }

event: done
data: { "status": "ok|warnings|errors", "spec_summary": { ... } }
```
