# Worker Anatomy & Contracts

Every Worker is a fully editable definition. Beginners edit only **goal + responsibility**;
everything else is generated and revealed under an advanced toggle (progressive disclosure).

```jsonc
{
  "id": "...", "name": "invoice_extractor",
  "identity": {
    "display_name": "Invoice Extraction Worker",
    "description": "Extracts structured fields from a PDF invoice",
    "responsibility": "Turn a raw PDF into validated invoice fields",
    "goal": "Given a PDF, return vendor, amount, date, line items as JSON",
    "category": "extraction", "icon": "file-scan", "tags": ["pdf", "extraction"]
  },
  "type": "ai",                              // ai | deterministic | hybrid
  "brain": { /* see canonical-schema.md */ },
  "skills": ["pdf_parse", "ocr"],
  "skill_config": { "requires_approval": false, "timeout": 60, "retry": {...} },
  "knowledge": ["vendor_master"],
  "memory": "none",                          // none | execution | session | project | persistent
  "rules": ["confidence_below_0_75_escalates"],
  "communication": {
    "callable_by": ["orchestrator"],
    "sends_to": ["vendor_validation"],
    "can_invoke": [],
    "parallel": false
  },
  "inputs":  { "schema": {...}, "required": ["pdf_path"], "example": {...} },
  "outputs": { "format": "json", "schema": {...}, "validation": "strict", "example": {...} },
  "evaluation": {
    "success_criteria": ["all required fields present"],
    "confidence": true, "quality_checks": [...],
    "deterministic_assertions": [...], "llm_eval": false,
    "human_eval": false, "retry_trigger": "confidence < 0.75"
  }
}
```

## Rules the architect follows when creating Workers

- One Worker owns **one** responsibility.
- Only add `brain` for `ai`/`hybrid`. Deterministic Workers have code, not a model.
- `system_instruction` is generated from `goal` + `responsibility`; raw-prompt editing
  is advanced-only.
- Add `memory` only when cross-step/session state is genuinely needed — otherwise `none`,
  and the architect explains the omission.
- Separate Workers when they have different **failure modes**.
