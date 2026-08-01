# Security & Permissions Model

Sutradhar classifies every Skill by risk and never silently executes destructive actions.

## Risk tiers

| Tier | Examples | Default |
|------|----------|---------|
| **Low** | calculator, read-only file access, local parsing, local retrieval | enabled |
| **Medium** | external HTTP, database read, web search | enabled, logged |
| **High** | shell command, file delete, file write outside workspace, DB write, send email/Slack/Teams, ERP update, git push, any external mutation | **disabled by default** |

## High-risk skills must support

- Disabled by default
- Explicit user approval before use
- Workspace sandbox (writes confined to the project workspace)
- Input validation
- Audit logging
- Timeout
- Dry-run mode

The architect proactively recommends a **Human approval** step before any external
mutation, and marks the relevant Skill `risk: high, requires_approval: true`.

## Privacy

- Local-first: model provider is Ollama; no data leaves the machine by default.
- No hidden telemetry; any analytics is opt-in.
- A privacy panel surfaces: model provider, whether data leaves the machine, files
  available to the project, skills with external access, stored project + run history.

## Generated projects

Generated repositories carry a `docs/security.md` describing which skills are high-risk,
how the sandbox works, and which env-provided credentials are required — never hard-coded.
