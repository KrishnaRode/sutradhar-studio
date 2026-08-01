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
- [ ] **Slice 6 — Generation**: staged code compiler, templates, validation, repair,
  file explorer, Monaco.
- [ ] **Slice 7 — Export/Versions**: versioning, architecture diff, ZIP, portable JSON.
- [ ] **Slice 8 — Polish**: animation, empty states, presentation mode, performance,
  a11y, E2E, docs.

## Session scope (Sunday Build #8)

Slices **1–4**: the credible heart — a developer can create a project from natural
language, watch a real staged architecture assemble on a custom canvas, edit concepts,
and validate the design, all against local Ollama with no API key. Later routes exist
with polished placeholder states so navigation is never dead.
