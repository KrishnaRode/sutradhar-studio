# UI Route Map

Next.js App Router. Left navigation rail is persistent; the main workspace swaps views;
a context-aware right inspector and a resizable bottom dock frame the canvas.

| Route | Screen | Slice |
|-------|--------|-------|
| `/` | Home dashboard — recent projects, two entry modes, Ollama status | 1 |
| `/onboarding` | Welcome + Ollama detection + model setup | 3 |
| `/projects` | All projects | 1 |
| `/projects/new` | Create project (blank / template / describe-idea) | 1/4 |
| `/projects/[id]` | **Project workspace** (default → architect or canvas) | 1 |
| `/projects/[id]/architect` | NL idea input · requirement analysis · clarifications | 4 |
| `/projects/[id]/canvas` | Visual architecture canvas + inspector | 2 |
| `/projects/[id]/run` | Execution run + live visualization | 5 |
| `/projects/[id]/debug` | Synchronized debugger | 5 |
| `/projects/[id]/tests` | Test scenarios | 5/6 |
| `/projects/[id]/code` | Generated file explorer + Monaco | 6 |
| `/projects/[id]/versions` | Version history + diff | 7 |
| `/projects/[id]/present` | Presentation mode | 8 |
| `/library/workers` | Worker library | later |
| `/library/skills` | Skill library | later |
| `/library/knowledge` | Knowledge library | later |
| `/templates` | Template catalog | 4 |
| `/settings` | Model, theme, privacy, panels | 1 |

## Persistent chrome

- **Left rail**: Home · Projects · Architect · Canvas · Worker Library · Skill Library ·
  Knowledge · Runs · Tests · Exports · Settings.
- **Right inspector**: context-aware editor for the selected concept/connection.
- **Bottom dock** (resizable, collapsible): Timeline · Logs · Inputs · Outputs ·
  Variables · Tool calls · Memory · Tests · Errors · Terminal · Generated files.
- **Command palette** (`⌘K`): every primary action.

Panel sizes and visibility persist in settings.

## Slices 1–4 delivered here

Home, Projects, Create/Describe, Onboarding+Ollama setup, Architect flow with live
staged generation, Canvas with custom concept cards + inspector, Settings. Later routes
render polished empty/coming-soon states so navigation is never dead.
