<div align="center">

# 🪢 Sutradhar Studio

### AI Solution Architect for Production-Ready Agentic Applications

**Describe what you want to build. Sutradhar designs the architecture, lets you refine it
visually, runs it locally, and generates the complete project — all on your machine, with no API key.**

`🔒 Local-first` · `🔑 No API key` · `🧠 Ollama` · `🎨 Visual canvas` · `⚙️ Runs & generates` · `🪶 MIT`

<sub>Sunday Build · a working product, designed and shipped in a weekend.</sub>

</div>

---

> **Sutradhar** (सूत्रधार) is the director and thread-holder of a play — the one who ties the
> individual players into a coherent whole. Sutradhar Studio does the same for the parts of an
> agentic application: it decides which parts should be AI, which should stay deterministic,
> wires them together, and directs their execution.

## The problem it solves

Most developers can *describe* the app they want — *"read receipts, extract the totals, get
finance to approve the big ones, export a ledger"* — but they get stuck at the **empty canvas**:
how many components? which need an LLM? which should stay plain code? which framework? where do
humans belong? how do I test and ship it?

Sutradhar Studio behaves like a **senior solution architect**. It reads your intent, decomposes
it into responsibilities, decides **AI vs deterministic vs hybrid** for each, designs a visual
execution workflow, explains its decisions, lets you edit everything, **runs it locally**, and
**generates a complete standalone repository**.

And it's honest: if your idea is a calculator, it will tell you an agentic workflow is overkill
instead of over-engineering it.

## The loop

```
   describe  ─▶  🧠 architect  ─▶  🎨 edit visually  ─▶  ▶️ run locally  ─▶  📦 generate repo  ─▶  ⬇️ export
   (idea)        (staged, local)    (custom canvas)      (human-in-loop)     (standalone)         (zip / json)
```

## What's inside

- **🧠 Natural-language architect** — a staged, inspectable local pipeline
  (interpret → **fit-check** → decompose → classify → generate → framework → clarify → validate).
  Streams each stage live. Never one giant prompt. Deliberately does **not** make everything an AI agent.
- **🎨 Visual canvas** — eight first-class concepts, not "nodes":
  **Manager · Worker · Skill · Knowledge · Rule · Human · Trigger · Output**, each with its own
  shape, colour and inspector. Drag, connect, auto-layout, validate, or edit in plain words.
- **▶️ Local execution engine** — run any workflow inside the IDE with a live timeline and
  canvas animation. Real **human pause/resume**, retries, rules, and — in live mode — real
  side-effects: it **writes files to your Downloads** and runs built-in skills.
- **👁️ Local vision** — upload receipt/photo inputs and a local multimodal model reads them
  (vendor, amount, date) — no cloud, no key.
- **🧮 AI scoring & ranking** — score any batch (resumes, leads, tickets) against criteria you
  provide, then rank — with a human approval gate before export.
- **📦 Code generation** — a compiler-like pipeline turns your architecture into a complete,
  **standalone, runnable repository** that passes its own smoke test. Never depends on Sutradhar.
- **🕓 Versions & export** — snapshot, diff, restore; export a ZIP or the portable
  `project.sutradhar.json` and re-import anywhere.

## See it work — four built-in demos

| Demo | Shows off |
|------|-----------|
| 🧾 **Invoice Approval** | AI extraction · deterministic **Rule** (amount > ₹50k) · **human approval** · audit report |
| 📄 **Resume Screener** | multi-file/CSV upload · **AI scoring** 0–100 with verdicts · deterministic ranking · CSV export |
| 🧾 **Receipt Scanner** | **local vision** (qwen2.5-VL) reads photos · amount rule · finance approval · expense ledger |
| 📊 **Lead Qualifier** | built **100% visually** — file in → AI score → rank → sales approves → ranked CSV |

Real output from the Resume Screener against a 10-candidate CSV + a detailed JD:

```
#1  95  Aisha Rahman     Highly sales-ready; deep async Python, cloud, mentoring
#3  85  Nimbus Health    Active RFP, clear pain, budget
#6   5  Willow Design    Not a fit — no budget, personal project
```

## Local-first, always

After models and dependencies are installed, Sutradhar runs **fully offline**. No account, no
subscription, no API key, no telemetry. Your data — invoices, resumes, receipts — never leaves
your machine. The generated projects run independently from Sutradhar too.

## Quick start

Requires **Python 3.11+**, **Node 18+**, and **[Ollama](https://ollama.com)** running locally.

```bash
git clone <your-repo> sutradhar && cd sutradhar
make setup          # backend venv (uv) + frontend deps
./run.sh            # start backend :8000 + frontend :3000 (or: make dev)
```

Open <http://localhost:3000>.

Pull a few local models (the router auto-detects and adapts):

```bash
ollama pull qwen2.5:7b-instruct   # architect + reasoning + scoring
ollama pull qwen2.5vl:7b          # vision (receipts / images)   — optional
ollama pull llama3.2:3b           # fast, light stages           — optional
```

`./run.sh stop` to stop · `./run.sh logs` to tail. See [docs/local-setup.md](docs/local-setup.md).

## Tech

**Modular monolith.** Next.js 14 + Tailwind (custom design system, dark/light) + XYFlow +
Zustand + TanStack Query on the front; FastAPI + SQLite (WAL) + SQLAlchemy + Ollama on the back.
The canonical **`project.sutradhar.json`** is the single source of truth — the canvas, the
execution graph, and every generated repo are projections of it.

<div align="center">
<sub>

`Next.js` · `FastAPI` · `SQLite` · `Ollama` · `XYFlow` · `Pydantic` · `qwen2.5` · `qwen2.5-VL`

</sub>
</div>

## Docs

[Architecture](docs/architecture.md) · [Canonical schema](docs/canonical-schema.md) ·
[Architect pipeline](docs/architect-pipeline.md) · [Execution engine](docs/execution-engine.md) ·
[Code generation](docs/code-generation.md) · [Security model](docs/security.md) ·
[Milestones](docs/milestones.md)

## Screenshots

<sub>Add screenshots to `docs/screenshots/` and link them here.</sub>

| Architect | Canvas | Run | Code |
|-----------|--------|-----|------|
| _staged design_ | _the eight concepts_ | _live execution + approval_ | _generated repo_ |

## Roadmap

All eight build slices are in (foundation → canvas → Ollama → architect → execution → generation
→ export/versions → polish), plus vision, AI scoring, real file I/O, and a fit-check. Next:
visual branch-pickers for Rules · a synchronized debugger · regeneration with protected regions ·
optional Monaco · a Playwright E2E in CI.

## License

MIT — see [LICENSE](LICENSE). Built local-first, for developers who'd rather own their tools.
