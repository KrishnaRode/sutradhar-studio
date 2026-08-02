"""Stage prompts. Each ends with the exact JSON shape and 'JSON only' instruction.

Guardrails are embedded directly: do not make everything an AI Worker; thresholds are
Rules; external mutations need Human approval; provisional architecture before questions.
"""

from __future__ import annotations

import json

SYSTEM_ARCHITECT = (
    "You are a senior software solution architect specializing in agentic applications. "
    "You decompose requirements into components and decide, per component, whether it should "
    "be AI, deterministic, or hybrid. You do NOT turn every responsibility into an AI agent — "
    "deterministic logic (thresholds, enum/status comparisons, parsing) must be a Rule or a "
    "deterministic Skill, never an LLM call. You recommend a Human approval step before any "
    "external mutation (sending email, updating an ERP, writing files, running shell, git push). "
    "You always reply with strict JSON only — no prose, no markdown fences."
)

SYSTEM_FAST = (
    "You are a concise assistant helping refine an agentic application's architecture. "
    "Reply with strict JSON only."
)


def interpret_prompt(raw: str) -> str:
    return f"""Analyze this application requirement and extract a structured interpretation.

REQUIREMENT:
\"\"\"{raw}\"\"\"

Return JSON with exactly these fields:
{{
  "goal": "one sentence describing what the application does",
  "users": ["intended user roles"],
  "inputs": ["what enters the system"],
  "outputs": ["what the system produces"],
  "business_rules": ["deterministic rules, thresholds, policies"],
  "data_sources": ["data the system reads"],
  "integrations": ["external systems it talks to"],
  "constraints": {{"local_only": true, "security": ["..."]}},
  "human_approvals": ["where a human must approve"],
  "persistence": ["what must be stored"],
  "deployment": "backend-api | cli | fullstack | automation",
  "interface": "how users interact",
  "uncertainties": ["genuinely ambiguous points needing clarification"]
}}
Use [] for unknown lists. JSON only."""


def fit_prompt(interp: dict) -> str:
    return f"""Decide whether an AGENTIC WORKFLOW — a pipeline of AI/deterministic workers, rules,
tools and human-approval steps — is the RIGHT shape for this application, or overkill.

GOOD FIT: document/data pipelines, multi-step processing, trigger→process→output automations,
tasks that genuinely need AI reasoning, retrieval, tools, or human approval.
POOR FIT (overkill): interactive utilities (calculators, chat UIs, games), a single
deterministic function, plain CRUD, or anything that is basically one input → one formula →
one output with no real multi-step process or AI need.

INTERPRETATION:
{json.dumps(interp, indent=2)}

Return JSON:
{{"fit": "good|marginal|poor",
  "reason": "one or two sentences on why",
  "recommendation": "if marginal/poor, what to do instead (e.g. 'this is a single deterministic function — you do not need agents; a minimal 2-3 concept design is enough')"}}
JSON only."""


def decompose_prompt(interp: dict, minimal: bool = False) -> str:
    guard = (
        "\nThis application is SIMPLE — keep it MINIMAL. Use as FEW responsibilities as possible "
        "(often just 1-3), prefer deterministic work, and do NOT over-decompose a trivial task.\n"
        if minimal
        else ""
    )
    return f"""Given this interpreted requirement, list the distinct RESPONSIBILITIES the system must
fulfil. Think like an architect: intake, classification, extraction, retrieval, validation,
transformation, decision-making, approval, notification, persistence, reporting, export.
Keep each responsibility single-purpose. Aim for 3-8 responsibilities — do not over-decompose.{guard}

INTERPRETATION:
{json.dumps(interp, indent=2)}

Return JSON:
{{"responsibilities": [{{"name": "short name", "description": "one line"}}]}}
JSON only."""


def classify_prompt(interp: dict, responsibilities: list) -> str:
    return f"""For EACH responsibility, choose the correct component type and justify it.

Allowed component_type values:
- "ai_worker": needs language understanding / generation / reasoning
- "deterministic_worker": procedural code, no LLM
- "hybrid_worker": AI reasoning plus deterministic code
- "rule": a pure deterministic decision (threshold, status, enum comparison) — NEVER an LLM
- "skill": a callable capability (HTTP, parse PDF, query DB, send email)
- "human": a human approval / review / correction step
- "trigger": what starts the workflow
- "output": a final or intermediate destination

Rules you MUST follow:
- Amount/threshold/status/enum comparisons -> "rule", never a worker.
- Do not classify more than necessary as ai_worker. Prefer deterministic where possible.
- Anything that mutates an external system -> pair it with a "human" approval.

INTERPRETATION:
{json.dumps(interp, indent=2)}

RESPONSIBILITIES:
{json.dumps(responsibilities, indent=2)}

Return JSON:
{{"classifications": [{{"responsibility": "name", "component_type": "...", "reason": "why"}}]}}
JSON only."""


def generate_prompt(interp: dict, classifications: list, minimal: bool = False) -> str:
    guard = (
        "\nIMPORTANT: this is a SIMPLE application — produce the SMALLEST architecture that works "
        "(as few workers/skills/rules as possible, prefer deterministic, no unnecessary manager). "
        "Do not invent components a trivial tool does not need.\n"
        if minimal
        else ""
    )
    return f"""Design the concrete architecture as a graph of named concepts. Use the classifications.{guard}
Refer to every concept by a short snake_case "name". Connect them in "flow" as ordered
[source_name, target_name] pairs describing execution order (include branches from rules,
approval edges into/out of humans, and the path to outputs).

Guidance:
- Exactly one trigger. Optionally one manager/orchestrator if coordination is non-trivial.
- Each ai/deterministic/hybrid worker owns ONE responsibility with a clear goal.
- Skills are capabilities attached to workers (list skill names under the worker's "skills").
- Rules have an expression and route via on_true / on_false (names of downstream concepts).
- Humans gate external mutations; set "resume" to the concept that follows approval.
- Outputs are terminal destinations.
- Mark any external-mutation skill risk:"high", requires_approval:true.

INTERPRETATION:
{json.dumps(interp, indent=2)}

CLASSIFICATIONS:
{json.dumps(classifications, indent=2)}

Return JSON with this exact shape:
{{
  "trigger": {{"name": "...", "kind": "manual|file-upload|api|schedule|webhook", "description": "..."}},
  "manager": {{"name": "orchestrator", "mode": "deterministic|ai|hybrid", "strategy": "sequential|routing|delegation|loop", "description": "..."}},
  "workers": [{{"name": "...", "worker_type": "ai|deterministic|hybrid", "responsibility": "...", "goal": "...", "category": "...", "skills": ["skill_name"], "knowledge": ["kn_name"], "memory": "none|execution|session|project|persistent", "rules": ["rule_name"]}}],
  "skills": [{{"name": "...", "capability": "...", "risk": "low|medium|high", "requires_approval": false, "impl": "builtin|python|api"}}],
  "knowledge": [{{"name": "...", "source": "documents|vector|db|api|repo|markdown|memory", "description": "..."}}],
  "rules": [{{"name": "...", "expression": "e.g. amount > 50000", "on_true": "concept_name", "on_false": "concept_name"}}],
  "humans": [{{"name": "...", "actions": ["approve","reject"], "description": "...", "resume": "concept_name"}}],
  "outputs": [{{"name": "...", "format": "json|markdown|pdf|docx|xlsx|db|file|email|chat", "description": "..."}}],
  "flow": [["trigger_name","worker_name"], ["worker_name","rule_name"]]
}}
JSON only."""


def framework_prompt(interp: dict, generated: dict) -> str:
    return f"""Recommend ONE execution framework for this architecture. Do NOT default to LangGraph.
Base the choice on real signals: branching, cycles/loops, human approvals, persistence,
retries, parallel execution, long-running tasks, dynamic routing, multi-agent coordination.

Allowed: "custom-python", "state-machine", "langgraph", "sequential", "event-driven", "queue".
- Linear pipeline, no branching -> "sequential" or "custom-python".
- Branching + retries + human pause + cycles -> "langgraph" or "state-machine".
- Fire-and-forget async fan-out -> "event-driven" or "queue".

INTERPRETATION:
{json.dumps(interp, indent=2)}

ARCHITECTURE (concept counts and flow):
{json.dumps(generated, indent=2)[:4000]}

Return JSON: {{"framework": "...", "reason": "specific justification citing the signals above"}}
JSON only."""


def technology_prompt(interp: dict, framework: str) -> str:
    return f"""Recommend a MINIMAL technology stack. Include only what the project needs — no
unnecessary technologies (no Kubernetes, no Redis/Celery unless clearly required).

Choose from: fastapi, python, pydantic, sqlalchemy, sqlite, postgresql, chroma, qdrant,
redis, celery, apscheduler, react, nextjs, streamlit, docker, langgraph, ollama.

INTERPRETATION:
{json.dumps(interp, indent=2)}
FRAMEWORK: {framework}

Return JSON:
{{"stack": ["..."], "output_profile": "backend-api|cli|fullstack|automation", "reason": "one line"}}
JSON only."""


def clarify_prompt(interp: dict, generated: dict) -> str:
    return f"""A provisional architecture already exists. Ask ONLY the questions that would
materially change it. Maximum 5. Prefer multiple-choice. Each question must map to a visible
architecture change. Skip anything already answered by the interpretation.

INTERPRETATION:
{json.dumps(interp, indent=2)}
ARCHITECTURE SUMMARY:
{json.dumps(generated, indent=2)[:3000]}

Return JSON:
{{"questions": [{{"question": "...", "options": ["A","B","C"], "priority": "high|medium|low", "affects": "what changes if answered"}}]}}
Return {{"questions": []}} if nothing material remains. JSON only."""


def modify_prompt(spec_summary: dict, instruction: str) -> str:
    return f"""The user wants to modify an existing agentic architecture with this instruction:
\"\"\"{instruction}\"\"\"

Current architecture summary:
{json.dumps(spec_summary, indent=2)[:4000]}

Return a JSON list of concrete operations to apply. Allowed ops:
{{"op":"add_concept","concept_type":"worker|skill|rule|human|trigger|output|manager|knowledge","name":"...","after":"existing_name_or_null","before":"existing_name_or_null","fields":{{}}}}
{{"op":"remove_concept","name":"..."}}
{{"op":"connect","source":"name","target":"name","kind":"flow|approval|error|retry|parallel"}}
{{"op":"update_concept","name":"...","fields":{{}}}}

Return JSON: {{"operations": [ ... ]}}. JSON only."""
