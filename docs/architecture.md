# Sutradhar Studio — Architecture

## Shape

A **modular monolith**, two processes in development:

```
┌──────────────────────────┐        ┌────────────────────────────────┐
│  frontend (Next.js)       │  HTTP  │  backend (FastAPI)             │
│  :3000                    │ ─────▶ │  :8000                         │
│  canvas · architect · IDE │  SSE   │  architect · execution · gen   │
└──────────────────────────┘        └───────────────┬────────────────┘
                                                     │
                          ┌──────────────────────────┼───────────────────────┐
                          ▼                           ▼                       ▼
                    SQLite (WAL)                 Ollama HTTP             Filesystem
                 system of record            local inference         ~/.sutradhar/
                          │
                          ▼
                    Chroma (optional)
                  semantic retrieval only
```

## Source-of-truth principle

The **canonical project specification** (`project.sutradhar.json`, mirrored in SQLite)
is the single source of truth. Everything else is a projection of it:

- The **visual canvas** renders the canonical concepts + layout.
- The **execution engine** compiles the canonical graph into a runnable plan.
- The **generated repository** is *compiled output* — never the source.

Changing the canvas mutates the canonical spec, which re-projects to every view.

## Backend modules

| Module        | Responsibility |
|---------------|----------------|
| `api`         | FastAPI routers, request/response schemas, SSE endpoints |
| `architect`   | Multi-stage NL→architecture pipeline (interpret → decompose → classify → generate → framework → clarify → validate) |
| `projects`    | Project + version CRUD, canonical spec assembly |
| `concepts`    | The 8 concept types (Manager, Worker, Skill, Knowledge, Rule, Human, Trigger, Output) + connections |
| `execution`   | Canonical execution graph, runner, events (Slice 5) |
| `generation`  | Staged code-generation compiler (Slice 6) |
| `validation`  | Architecture validation rules |
| `providers`   | Ollama client, model detection, model router, hardware profiling |
| `models`      | Pydantic domain models + SQLAlchemy ORM |
| `storage`     | Engine, session, repository layer, paths under `~/.sutradhar` |
| `knowledge`   | Chroma-backed retrieval (optional/lazy) |
| `libraries`   | Reusable Worker / Skill / Template libraries |
| `templates`   | Built-in project templates (Invoice Approval, etc.) |
| `feedback`    | Checkpoint answers that mutate the spec |
| `runs`        | Run metadata + event log |
| `exports`     | ZIP + portable JSON export/import |
| `settings`    | Model config, theme, privacy, panel state |

Modules communicate through a **service layer** over a **repository layer**; no module
reaches into another's ORM directly.

## Frontend structure

Route-driven Next.js App Router. Global state in **Zustand** (canvas graph, active
project, panels); server state in **TanStack Query**. The canvas is **XYFlow** with a
fully custom node/edge renderer — no default library styling. Design tokens live in CSS
variables driving both dark and light themes.

## The architect pipeline

Deliberately staged and inspectable — never one giant prompt. Each stage returns strict
structured JSON, is individually retryable, and streams progress to the UI over SSE. See
[architect-pipeline.md](architect-pipeline.md).

## Local AI

Ollama only, by default. A **model router** maps task categories (fast-chat, structured
extraction, architecture planning, code-gen, repair, evaluation, summarization) to
installed models based on hardware, context length, and availability. It never assumes a
specific model exists — it detects `ollama list` and adapts. See
[model-recommendations.md](model-recommendations.md).
