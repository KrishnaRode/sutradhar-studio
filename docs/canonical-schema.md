# Canonical Project Specification (`project.sutradhar.json`)

The portable, versioned, schema-validated contract for a project. It is Git-friendly,
human-readable, importable and exportable, and is the single source of truth from which
the canvas, execution graph, and generated repository all derive.

The authoritative schema is the Pydantic model tree in
`backend/app/models/spec.py` (`ProjectSpec`). This document is the human summary.

## Top-level shape

```jsonc
{
  "schema_version": "1.0",
  "id": "uuid",
  "meta": {
    "name": "Invoice Approval System",
    "slug": "invoice-approval-system",
    "description": "...",
    "tagline": "...",
    "created_at": "2026-08-01T...",
    "updated_at": "2026-08-01T..."
  },
  "requirement": {
    "raw": "Build a local invoice-processing application ...",
    "goal": "...",
    "users": ["finance analyst", "..."],
    "inputs": ["PDF invoice"],
    "outputs": ["audit report", "ERP update"],
    "business_rules": ["amount > 50000 requires finance approval"],
    "data_sources": ["vendor master"],
    "integrations": ["ERP"],
    "constraints": { "local_only": true, "security": ["..."] },
    "human_approvals": ["finance approval above threshold"],
    "persistence": ["invoice results", "audit log"],
    "deployment": "backend-api",
    "uncertainties": ["which ERP system"]
  },
  "concepts": {
    "managers":  [ Manager,  ... ],
    "workers":   [ Worker,   ... ],
    "skills":    [ Skill,    ... ],
    "knowledge": [ Knowledge,... ],
    "rules":     [ Rule,     ... ],
    "humans":    [ Human,    ... ],
    "triggers":  [ Trigger,  ... ],
    "outputs":   [ Output,   ... ]
  },
  "connections": [
    { "id": "...", "source": "conceptId", "target": "conceptId",
      "kind": "flow|retry|error|approval|parallel", "label": "..." }
  ],
  "layout": {
    "conceptId": { "x": 0, "y": 0, "collapsed": true }
  },
  "technology": {
    "framework": "custom-python | state-machine | langgraph | sequential | event-driven | queue",
    "framework_reason": "...",
    "stack": ["fastapi", "pydantic", "sqlite", "ollama"],
    "output_profile": "backend-api | cli | fullstack | automation"
  },
  "tests": [ Scenario, ... ],
  "decisions": [ { "topic": "...", "decision": "...", "reason": "..." } ],
  "validation": { "status": "ok|warnings|errors", "issues": [ ValidationIssue ] },
  "generation": { "options": { ... }, "manifest": [ ... ] },
  "version": { "number": 3, "name": "added approval", "notes": "...", "parent": 2 }
}
```

## The 8 concept types

All concepts share `id`, `name`, `display_name`, `description`, `tags`, `icon`.

- **Manager** — `mode: deterministic|ai|hybrid`, `strategy`, `brain?`, coordinates Workers.
- **Worker** — `type: ai|deterministic|hybrid`, plus the full Worker anatomy:
  `identity`, `brain`, `skills[]`, `knowledge[]`, `memory`, `rules[]`, `communication`,
  `inputs`, `outputs`, `evaluation`. See [worker-contracts.md](worker-contracts.md).
- **Skill** — `capability`, `risk: low|medium|high`, `requires_approval`, `timeout`,
  `retry`, `permissions`, `impl: builtin|python|api`.
- **Knowledge** — `source: documents|vector|db|api|repo|markdown|memory`,
  `retrieval` (strategy, top_k, threshold, citations).
- **Rule** — `expression`, `branches: { true: conceptId, false: conceptId }`.
- **Human** — `actions[]` (approve/reject/revise/edit/feedback/resume), `resume_target`.
- **Trigger** — `kind: manual|file-upload|api|schedule|webhook|folder-watch|db|email|queue`.
- **Output** — `format: chat|markdown|json|pdf|docx|pptx|xlsx|email|api|db|file|zip`.

## The `brain` block (AI / hybrid only)

```jsonc
{
  "provider": "ollama",
  "model": "qwen2.5:7b-instruct",
  "temperature": 0.2,
  "context_size": 8192,
  "reasoning_mode": "off|light|deep",
  "structured_output": { "$schema": "..." },
  "system_instruction": "generated from goal + responsibility",
  "max_iterations": 4,
  "timeout": 120,
  "fallback_model": "llama3.2:3b",
  "retry": { "attempts": 2, "backoff": "exponential" }
}
```

`system_instruction` is **generated** from the Worker's goal/responsibility. Raw prompt
editing is an advanced-mode affordance, hidden by default.
