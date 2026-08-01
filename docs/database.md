# Database Design

**SQLite** with WAL mode is the system of record. SQLAlchemy 2.0 ORM + a repository
layer. Chroma stores embeddings only; the filesystem stores blobs. Nothing about a
project lives *only* in Chroma or the filesystem.

Location: `~/.sutradhar/sutradhar.db` (override with `SUTRADHAR_HOME`).

## Core tables (Slices 1–4)

| Table | Purpose |
|-------|---------|
| `projects` | id, name, slug, description, tagline, output_profile, framework, created/updated |
| `project_versions` | id, project_id, number, name, notes, parent_number, spec_json (full canonical snapshot), created_at |
| `requirements` | id, project_id, raw, structured_json (Stage-1 interpretation) |
| `concepts` | id, project_id, type, name, display_name, description, config_json, tags |
| `connections` | id, project_id, source_id, target_id, kind, label |
| `layout` | project_id, concept_id, x, y, collapsed |
| `architect_jobs` | id, project_id, status, stage, stages_json (per-stage output + timing), error |
| `clarifications` | id, project_id, question, options_json, priority, answer, affects_json |
| `decisions` | id, project_id, topic, decision, reason |
| `validations` | id, project_id, status, issues_json, ran_at |
| `settings` | key, value_json (singleton-ish: model config, theme, privacy, panels) |
| `model_configs` | id, task_category, provider, model, params_json |

## Later slices (created but mostly empty until their slice lands)

| Table | Slice | Purpose |
|-------|-------|---------|
| `runs` | 5 | run metadata: status, trigger, started/ended, tokens |
| `run_events` | 5 | timeline events (typed), concept_id, payload_json, ts |
| `test_scenarios` | 5/6 | name, input_json, expected_json, assertions_json |
| `generation_jobs` | 6 | phase, status, manifest_json, errors_json |
| `exports` | 7 | kind (zip/json), path, created_at |
| `library_items` | later | reusable workers/skills/templates |

## Conventions

- All ids are UUID strings.
- `*_json` columns hold validated Pydantic-serialized JSON (never free-form).
- Repositories return **domain models** (Pydantic), never ORM rows, across module lines.
- Migrations: Alembic scaffolded; for the MVP `Base.metadata.create_all` bootstraps a
  fresh DB and a lightweight version stamp guards forward changes.
