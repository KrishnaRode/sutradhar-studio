# Model Recommendations & Router

Sutradhar never assumes a specific model exists. It calls `ollama list`, classifies what
is installed, and routes each task to the best available model for the current hardware.

## Task categories → preferred models

| Category | Purpose | Preferred (in order) |
|----------|---------|----------------------|
| `fast_chat` | clarifications, UI replies, naming, small edits | qwen3:8b · qwen2.5:7b-instruct · llama3.2:3b |
| `structured_extraction` | Stage-1 requirement JSON | qwen2.5:7b-instruct · qwen3:8b · qwen3:14b |
| `architecture_planning` | Stages 2–6 | qwen3:14b · qwen2.5:7b-instruct · qwen3:8b |
| `code_generation` | Slice 6 repo gen | qwen3-coder · devstral · qwen3:14b |
| `code_repair` | focused patch re-asks | qwen3-coder · qwen3:14b |
| `evaluation` | quality/eval checks | qwen2.5:7b-instruct · qwen3:8b |
| `summarization` | requirement summaries | llama3.2:3b · qwen2.5:7b-instruct |

The router picks the **first preferred model that is actually installed**; if none match,
it falls back to any installed model, preferring larger instruct/coder families for
reasoning tasks and smaller ones for chat.

## Hardware-aware profiles

| RAM | Profile | Suggested architect model |
|-----|---------|---------------------------|
| ≤ 8 GB | `constrained` | a 3–4B class model (llama3.2:3b) |
| 16 GB | `standard` | qwen3:8b / qwen2.5:7b-instruct |
| 24 GB | `comfortable` | qwen3:14b |
| ≥ 32 GB | `workstation` | qwen3:30b (optional) |

The UI shows a clear warning before selecting a model whose size approaches available
memory, and never auto-loads two large models at once.

## This machine (detected at build time)

Installed: `qwen2.5:7b-instruct`, `qwen3-coder:latest`, `llama3.2:3b`.
Defaults chosen by the router here:

- architect / structured / planning → **qwen2.5:7b-instruct**
- fast chat / clarify → **llama3.2:3b** (or qwen2.5:7b-instruct)
- code generation → **qwen3-coder:latest**

## Configuration

Per-task routing is editable in **Settings → Models** and persisted to `model_configs`.
Advanced params (temperature, context, timeout, reasoning mode, structured output,
fallback model) are hidden behind an advanced toggle.
