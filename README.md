<div align="center">

# Sutradhar Studio

### AI Solution Architect for Production-Ready Agentic Applications

**Turn your idea into an agentic application.** Describe what you want to build.
Sutradhar designs the architecture, lets you refine it visually, runs it locally,
and generates the complete project.

`Local AI` · `No API key required` · `Editable architecture` · `Runnable project` · `No platform lock-in`

</div>

---

> **Sutradhar** (सूत्रधार) — the director and connector who brings individual roles
> together into a coherent whole. Sutradhar Studio does the same for the components
> of an agentic application: it decides which parts should be AI, which should stay
> deterministic, wires them together, and directs their execution.

## Why Sutradhar exists

Most developers can describe the application they want — *"process invoices, ask
finance for approval above ₹50,000, update the ERP, generate an audit report"* — but
they get stuck at the empty canvas: how many components, which should use an LLM,
which framework, where humans belong, how to test it, how to ship it.

Sutradhar Studio behaves like a senior solution architect. It reads your intent,
decomposes it into responsibilities, decides **AI vs deterministic vs hybrid** for
each, designs a visual execution workflow, explains its decisions, lets you edit
everything, runs it locally, and generates a complete standalone repository.

It deliberately **does not** turn every responsibility into an AI agent.

## Core capabilities

- **Natural-language architect** — a multi-stage local pipeline (interpret →
  decompose → classify → architect → recommend framework → validate).
- **Visual architecture canvas** — Managers, Workers, Skills, Knowledge, Rules,
  Humans, Triggers, Outputs. Not "nodes".
- **Two entry modes** — describe an idea, or start visually. Move between them freely.
- **Local-first execution** — run and simulate workflows inside the IDE.
- **Project generation** — a staged, compiler-like pipeline produces a complete,
  standalone repository that runs without Sutradhar.
- **Local AI runtime** — Ollama by default, hardware-aware model routing, no cloud key.

## Local-first, always

After models and dependencies are installed, Sutradhar runs fully offline. No account,
no subscription, no API key, no telemetry, no data leaves your machine.

## Setup

Requires: **Python 3.11+**, **Node 18+**, **[Ollama](https://ollama.com)** running locally.

```bash
make setup     # create backend venv + install frontend deps
make dev       # run backend (:8000) and frontend (:3000) together
```

Or manually — see [docs/local-setup.md](docs/local-setup.md).

Pull at least one model Sutradhar can use as its architect brain:

```bash
ollama pull qwen2.5:7b-instruct     # or qwen3:8b / qwen3:14b on bigger machines
```

## Demo walkthrough

1. `make dev`, open <http://localhost:3000>
2. Confirm Ollama is detected and pick an installed model
3. Click **Describe your idea**, paste the invoice-processing requirement
4. Watch the architecture assemble; answer the contextual clarifications
5. Edit a Worker, add a Rule, validate the architecture
6. Open the **Invoice Approval System** built-in template to see the full flow

## Architecture overview

A **modular monolith**: Next.js frontend + FastAPI backend, SQLite as the system of
record, optional Chroma for semantic retrieval, Ollama for local inference. The
**canonical project specification** (`project.sutradhar.json`) is the single source of
truth; the visual canvas and any generated repository both derive from it.

See [docs/architecture.md](docs/architecture.md).

## Roadmap

All eight slices are in: Foundation · Canvas · Ollama · Architect · Execution ·
Generation · Export/Versions · Polish. The full loop works end to end — describe →
architect → edit → run (with human approval) → generate a standalone repo → export.
See [docs/milestones.md](docs/milestones.md).

## License

MIT — see [LICENSE](LICENSE).
