# Execution Engine

The engine runs a workflow **inside the IDE**, locally. It executes a *canonical
execution graph* that is independent of the visual canvas, so the same model can later be
compiled into custom-Python or LangGraph adapters.

## Canonical execution graph

`backend/app/execution/graph.py` compiles a `ProjectSpec` into an `ExecGraph`:

- **Flow nodes**: Trigger, Manager, Worker, Rule, Human, Output.
- **Attachments**: Skills and Knowledge are *not* flow nodes — they are looked up by the
  Worker that owns them and surfaced as `skill_called` / `knowledge_retrieved` events.
- **Edges**: the spec's connections (`flow`, `approval`, `parallel`, `retry`, `error`).
- **Entries**: Triggers, else any flow node with no incoming flow edge.

## Runner

`backend/app/execution/engine.py` is an async generator that yields timestamped events and
mutates a **fully serializable run state** (`variables`, `flat`, `frontier`, `visited`,
`tokens`, `human_node`). Because the state serializes to JSON, a run can suspend at a Human
step and resume later from exactly where it paused.

Per node type:

| Node | Behavior |
|------|----------|
| Trigger | seeds the shared context from the run input |
| Manager | delegation — passes control to its flow successors |
| Worker | AI/hybrid → real Ollama call in **live** mode (retry + timeout); deterministic or **simulate** mode → instant offline stub. Emits `model_requested`, `skill_called`, `knowledge_retrieved`, `output_validated`. |
| Rule | evaluates its expression with the safe evaluator (`expr.py`) over the flat namespace, routes to `branch_true` / `branch_false` |
| Human | **suspends** the run (`human_requested`); resumes on an approve/reject decision |
| Output | captures the final result; terminal |

Loop safety: a hard `MAX_STEPS` cap; `visited` prevents re-running a node.

## Modes

- **simulate** (default) — deterministic, instant, offline. Every skill runs as a dry-run;
  no model is called. Ideal for testing branches and the human flow.
- **live** — AI/hybrid Workers call the routed Ollama model and produce real JSON outputs.

## Events

`node_started · node_completed · node_failed · node_skipped · skill_called ·
knowledge_retrieved · model_requested · output_validated · rule_unresolved ·
human_requested · human_resolved · run_completed · run_failed`

Each event carries `concept_id` so the UI can highlight the concept on the canvas, and a
`payload` (output, branch, model, tokens, ms). Events are persisted to `run_events` and
streamed live over SSE (`GET /api/runs/{id}/stream`).

## Human pause / resume

1. The engine reaches a Human node → emits `human_requested`, persists state, sets the run
   `waiting_human`, and the stream ends.
2. The UI shows Approve / Reject. `POST /api/runs/{id}/resume` stores the decision.
3. Re-opening the stream restores state, injects the decision, and continues (approve →
   resume target / successors; reject → `run_failed`).

## Safe expression evaluator

`expr.py` parses Rule expressions (`amount > 50000`, `confidence < 0.75`,
`status == 'approved'`, `a < 3 and b`) with a Python `ast` allowlist — comparisons, boolean
logic, arithmetic, literals and variables only. Anything else raises `UnresolvedExpression`,
and the engine records a `rule_unresolved` event rather than executing arbitrary code.

## API

`POST /api/projects/{id}/runs` · `GET /api/projects/{id}/runs` ·
`GET /api/runs/{id}` · `GET /api/runs/{id}/stream` (SSE) · `POST /api/runs/{id}/resume`.
