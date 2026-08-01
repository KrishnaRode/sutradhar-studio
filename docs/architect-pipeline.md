# The Architect Pipeline

The natural-language → architecture engine. **Never one giant prompt.** Eight structured,
inspectable, individually-retryable stages. Each returns strict JSON validated against a
Pydantic schema; a repair pass re-asks the model on validation failure. Progress streams
to the UI over SSE so the user sees value within seconds.

| # | Stage | Model task | Output |
|---|-------|-----------|--------|
| 1 | **Interpret** | structured-extraction | `RequirementSpec` — goal, users, inputs, outputs, rules, data sources, integrations, constraints, approvals, persistence, deployment, uncertainties |
| 2 | **Decompose** | architecture-planning | list of responsibilities (intake, classify, extract, validate, decide, approve, notify, persist, report, export, …) |
| 3 | **Classify** | architecture-planning | per responsibility → `{component_type, reason}` (ai/deterministic/hybrid worker · skill · rule · human · trigger · output) **with justification** |
| 4 | **Generate** | architecture-planning | concrete concepts (Managers, Workers, Skills, Knowledge, Rules, Humans, Triggers, Outputs) + connections + execution order + parallel/retry/error/approval paths |
| 5 | **Framework** | architecture-planning | `{framework, reason}` chosen from signals (branching, cycles, approvals, persistence, retries, parallelism, dynamic routing) — **not** always LangGraph |
| 6 | **Technology** | architecture-planning | minimal stack — no unnecessary tech |
| 7 | **Clarify** | fast-chat | ≤5 contextual, mostly multiple-choice questions, each tied to a visible architecture change; only asked **after** a provisional architecture exists |
| 8 | **Validate** | (deterministic) | graph checks: unreachable concepts, cycles without exit, orphan skills/outputs, humans without resume, unnecessary AI, missing error handling, unsafe capabilities, missing persistence |

## Guardrails baked into the prompts

- Do **not** convert every responsibility into an AI Worker — prefer Rules/Skills for
  deterministic work, and say why in `reason`.
- Threshold/enum/status comparisons → **Rule**, never an LLM call.
- External-mutation skills (email, ERP, shell, file-write) → recommend **Human approval**
  and mark `risk: high`.
- Provisional architecture first, questions second.

## Robustness

- **Structured output**: each stage prompt ends with the exact JSON schema and an
  instruction to emit JSON only. Responses are extracted (fenced-block tolerant) and
  Pydantic-validated.
- **Repair loop**: on validation failure, one focused re-ask including the validation
  error; bounded retries; honest failure surfaced to the UI, never a silent fallback.
- **Model routing**: stages 1–6 use the reasoning model (`qwen2.5:7b-instruct` /
  `qwen3:14b`); stage 7 (clarify) uses the **smallest installed model** (`llama3.2:3b`
  here) for speed. Stage 8 is pure Python — no model.
- **Reload-safe execution**: the pipeline runs as a background task (`architect/runner.py`)
  that survives client disconnects and buffers events in memory. Opening the stream
  **attaches** to an in-progress run and replays it — reloading the page never restarts the
  pipeline. `?restart=1` (the Re-run button) forces a fresh run.
- **Offline-real**: if no model is installed, the pipeline refuses clearly and points the
  user to `ollama pull`, rather than fabricating an architecture.

## Determinism where it matters

Stage 8 validation is deterministic Python over the canonical graph (NetworkX-free,
adjacency-list). "Validation succeeded" is only ever reported when these checks actually
ran.
