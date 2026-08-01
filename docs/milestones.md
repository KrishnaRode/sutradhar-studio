# Implementation Milestones

Built in **vertical slices**. Every slice stays runnable.

- [x] **Slice 1 — Foundation**: monorepo, FastAPI + SQLite, project CRUD, Next.js design
  system, dark/light theme, navigation, settings. *(this session)*
- [x] **Slice 2 — Canvas**: 8 concept types, custom cards, drag/connect, persistence,
  inspector, auto-layout, basic validation. *(this session)*
- [x] **Slice 3 — Ollama**: detection, model listing, hardware profiling, model router,
  streaming, structured JSON, error handling. *(this session)*
- [x] **Slice 4 — Architect**: staged NL pipeline (interpret → decompose → classify →
  generate → framework → clarify → validate), SSE streaming to canvas, clarifications,
  NL modify. *(this session)*
- [x] **Slice 5 — Execution**: canonical execution graph, local runner (simulate + live),
  Rule branching, Manager delegation, Skill/Knowledge events, retry/timeout, **human
  pause/resume**, SSE event stream, timeline + canvas execution overlay. *(this session)*
- [x] **Slice 6 — Generation**: deterministic staged compiler → complete standalone repo,
  static + **runtime (subprocess smoke test)** validation, file explorer + custom code
  viewer with syntax highlighting. *(this session)*
- [x] **Slice 7 — Export/Versions**: version snapshot / list / restore / diff, ZIP export,
  portable JSON export + import (drop-to-import). *(this session)*
- [x] **Slice 8 — Polish**: presentation mode, empty/loading/success states, reduced-motion,
  full docs. E2E harness (Playwright) scaffolded — running it needs `npx playwright install`.
  *(this session)*

## What's done

All eight slices landed. A developer can create a project from natural language, watch a
real staged architecture assemble on a custom canvas against local Ollama (no API key),
edit and validate it, **run it locally with human pause/resume**, **generate a complete
standalone repository that passes its own smoke test**, version/diff/restore it, and
**export it as a ZIP or portable JSON**.

## Known follow-ups

- Full debugger tab (Run view already gives timeline + canvas overlay).
- Regeneration with protected regions / file diffs (currently overwrites `generated/`).
- Monaco editor (currently a clean custom read-only viewer, chosen for offline reliability).
- Run the Playwright E2E in CI (`npx playwright install chromium && npm run e2e`).
