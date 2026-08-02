"""Deterministic repository generator.

Turns a :class:`ProjectSpec` into a complete, standalone, runnable FastAPI project. The
generated project defaults to SIMULATE mode so it runs and its tests pass without Ollama;
AI workers call the local model when ``SIMULATE=false``. Nothing generated depends on
Sutradhar Studio.
"""

from __future__ import annotations

import json
import re
from typing import Any

from ..execution.graph import compile_graph
from ..models.spec import ProjectSpec
from ..providers.router import ModelRouter
from . import static_files as sf


def _ident(name: str, used: set[str]) -> str:
    base = re.sub(r"\W+", "_", name.strip().lower()).strip("_") or "node"
    if base[0].isdigit():
        base = "n_" + base
    ident = base
    i = 2
    while ident in used:
        ident = f"{base}_{i}"
        i += 1
    used.add(ident)
    return ident


async def build_repo(spec: ProjectSpec, default_model: str | None = None) -> dict[str, str]:
    if default_model is None:
        try:
            router = await ModelRouter.load()
            default_model = router.names[0] if router.names else None
        except Exception:  # noqa: BLE001
            default_model = None
    default_model = default_model or "qwen2.5:7b-instruct"

    graph = compile_graph(spec)

    # Stable, unique python identifiers per flow node + skill.
    used: set[str] = set()
    node_name: dict[str, str] = {}
    for n in graph.nodes.values():
        node_name[n.id] = _ident(n.name, used)
    skill_used: set[str] = set()
    skill_name: dict[str, str] = {}
    for sid, s in graph.skills.items():
        skill_name[sid] = _ident(s.get("name", sid), skill_used)

    files: dict[str, str] = {}
    has_ai = any(
        n.config.get("worker_type") in ("ai", "hybrid")
        for n in graph.nodes.values()
        if n.type == "worker"
    )

    # --- static generic modules -------------------------------------------
    files["app/__init__.py"] = '"""Generated agentic application."""\n'
    files["app/config.py"] = sf.CONFIG_PY
    files["app/_expr.py"] = sf.EXPR_PY
    files["app/models.py"] = sf.MODELS_PY
    files["app/api.py"] = sf.API_PY
    files["app/orchestration/__init__.py"] = ""
    files["app/orchestration/orchestrator.py"] = sf.ORCHESTRATOR_PY
    files["app/sink.py"] = sf.SINK_PY
    files["app/main.py"] = sf.MAIN_PY.format(
        title=spec.meta.name, description=spec.meta.description.replace('"', "'") or spec.meta.name
    )
    if has_ai:
        files["app/llm.py"] = sf.LLM_PY

    # --- graph.py (the canonical execution graph as data) -----------------
    files["app/graph.py"] = _graph_module(spec, graph, node_name, skill_name, default_model)

    # --- per-node modules --------------------------------------------------
    files["app/workers/__init__.py"] = ""
    files["app/rules/__init__.py"] = ""
    files["app/skills/__init__.py"] = ""
    worker_mods, rule_mods, skill_mods = [], [], []

    for n in graph.nodes.values():
        if n.type == "worker":
            nm = node_name[n.id]
            files[f"app/workers/{nm}.py"] = _worker_module(n, nm, default_model)
            worker_mods.append(nm)
        elif n.type == "rule":
            nm = node_name[n.id]
            files[f"app/rules/{nm}.py"] = _rule_module(n, nm)
            rule_mods.append(nm)

    for sid, s in graph.skills.items():
        nm = skill_name[sid]
        files[f"app/skills/{nm}.py"] = _skill_module(s, nm)
        skill_mods.append(nm)

    files["app/registry.py"] = _registry_module(worker_mods, rule_mods, skill_mods)

    # --- project scaffolding ----------------------------------------------
    files["requirements.txt"] = _requirements(has_ai)
    files[".env.example"] = "OLLAMA_BASE_URL=http://localhost:11434\nSIMULATE=true\n"
    files[".gitignore"] = sf.GITIGNORE
    files["Dockerfile"] = sf.DOCKERFILE
    files["Makefile"] = _makefile()
    files["project.sutradhar.json"] = json.dumps(spec.model_dump(mode="json", by_alias=True), indent=2)
    files["README.md"] = _readme(spec, graph, has_ai)

    # --- tests + docs ------------------------------------------------------
    files["pytest.ini"] = "[pytest]\nasyncio_mode = auto\n"
    files["tests/__init__.py"] = ""
    files["tests/test_smoke.py"] = _smoke_test(spec, graph)
    files["docs/architecture.md"] = _architecture_doc(spec, graph)
    files["docs/decisions.md"] = _decisions_doc(spec)
    files["docs/security.md"] = _security_doc(graph)

    return files


# --------------------------------------------------------------------------- #
# graph.py
# --------------------------------------------------------------------------- #
def _graph_module(spec, graph, node_name, skill_name, default_model) -> str:
    nodes: dict[str, dict] = {}
    for n in graph.nodes.values():
        entry: dict[str, Any] = {
            "id": n.id, "type": n.type, "name": node_name[n.id], "display_name": n.display_name,
        }
        c = n.config
        if n.type == "worker":
            entry["worker_type"] = c.get("worker_type", "ai")
            entry["skills"] = c.get("skills", [])
            entry["knowledge"] = c.get("knowledge", [])
        if n.type == "rule":
            entry["expression"] = c.get("expression", "")
            entry["branch_true"] = c.get("branch_true")
            entry["branch_false"] = c.get("branch_false")
        if n.type == "human":
            entry["actions"] = c.get("actions", ["approve", "reject"])
        if n.type == "output":
            entry["format"] = c.get("format", "json")
        nodes[n.id] = entry

    edges = [{"source": e.source, "target": e.target, "kind": e.kind} for e in graph.edges]
    skills = {
        sid: {"name": skill_name[sid], "display_name": s.get("display_name", ""),
              "risk": s.get("risk", "low"), "requires_approval": s.get("requires_approval", False)}
        for sid, s in graph.skills.items()
    }
    knowledge = {
        kid: {"name": k.get("name", kid), "display_name": k.get("display_name", "")}
        for kid, k in graph.knowledge.items()
    }
    header = '"""Canonical execution graph (generated). Data only — no logic."""\n\n'
    return (
        header
        + f"NODES = {_pyliteral(nodes)}\n\n"
        + f"EDGES = {_pyliteral(edges)}\n\n"
        + f"ENTRIES = {_pyliteral(graph.entries)}\n\n"
        + f"SKILLS = {_pyliteral(skills)}\n\n"
        + f"KNOWLEDGE = {_pyliteral(knowledge)}\n\n"
        + f"DEFAULT_MODEL = {default_model!r}\n"
    )


def _pyliteral(obj: Any) -> str:
    """Serialize to a valid Python literal (True/False/None, not JSON true/false/null)."""
    return repr(obj)


# --------------------------------------------------------------------------- #
# per-node modules
# --------------------------------------------------------------------------- #
def _worker_module(node, module_name: str, default_model: str) -> str:
    c = node.config
    wt = c.get("worker_type", "ai")
    goal = (c.get("goal") or "").replace('"""', "'''")
    resp = (c.get("responsibility") or "").replace('"""', "'''")
    brain = c.get("brain") or {}
    model = brain.get("model") or default_model
    system = (brain.get("system_instruction") or f"You are {node.display_name}.").replace('"""', "'''")

    doc = f'"""{node.display_name} — {resp or goal or "worker"}."""'
    if wt == "deterministic":
        body = (
            f"{doc}\n"
            "from __future__ import annotations\n"
            "from typing import Any\n\n\n"
            "async def run(ctx: dict[str, Any]) -> dict[str, Any]:\n"
            f"    # Deterministic worker. Responsibility: {resp or goal}\n"
            "    # TODO: implement the real logic here.\n"
            f'    return {{"worker": "{module_name}", "ok": True}}\n'
        )
        return body

    return (
        f"{doc}\n"
        "from __future__ import annotations\n"
        "from typing import Any\n"
        "from app.config import settings\n\n"
        f'SYSTEM = """{system}"""\n'
        f'GOAL = """{goal}"""\n'
        f'MODEL = "{model}"\n\n\n'
        "async def run(ctx: dict[str, Any]) -> dict[str, Any]:\n"
        f'    """{resp or goal}"""\n'
        "    if settings.simulate:\n"
        f'        return {{"worker": "{module_name}", "ok": True, "note": "simulated output"}}\n'
        "    from app.llm import generate_json\n"
        '    prompt = f"Goal: {GOAL}\\nInput: {ctx}\\nRespond with a concise JSON object."\n'
        "    result = await generate_json(MODEL, prompt, system=SYSTEM)\n"
        '    return result if isinstance(result, dict) else {"result": result}\n'
    )


def _rule_module(node, module_name: str) -> str:
    expr = (node.config.get("expression") or "").replace('"', '\\"')
    return (
        f'"""{node.display_name} — deterministic decision (generated)."""\n'
        "from __future__ import annotations\n"
        "from typing import Any\n"
        "from app._expr import evaluate, UnresolvedExpression\n\n"
        f'EXPRESSION = "{expr}"\n\n\n'
        "def evaluate_rule(ctx: dict[str, Any]) -> bool:\n"
        "    try:\n"
        "        return evaluate(EXPRESSION, ctx)\n"
        "    except UnresolvedExpression:\n"
        "        return False\n"
    )


def _skill_module(skill: dict, module_name: str) -> str:
    risk = skill.get("risk", "low")
    cap = (skill.get("capability") or skill.get("display_name") or module_name).replace('"""', "'''")
    guard = ""
    if risk == "high":
        guard = (
            "    import os\n"
            '    if os.getenv("ALLOW_HIGH_RISK", "false").lower() != "true":\n'
            f'        return {{"skill": "{module_name}", "skipped": True, '
            '"reason": "high-risk skill disabled; set ALLOW_HIGH_RISK=true to enable"}\n'
        )
    return (
        f'"""{skill.get("display_name", module_name)} — capability (risk: {risk}) (generated)."""\n'
        "from __future__ import annotations\n"
        "from typing import Any\n\n"
        f'RISK = "{risk}"\n\n\n'
        "def call(ctx: dict[str, Any]) -> dict[str, Any]:\n"
        f'    """{cap}"""\n'
        f"{guard}"
        "    # TODO: implement the real capability.\n"
        f'    return {{"skill": "{module_name}", "ok": True}}\n'
    )


def _registry_module(workers: list[str], rules: list[str], skills: list[str]) -> str:
    lines = ['"""Registry mapping node names to their callables (generated)."""',
             "from __future__ import annotations", ""]
    for w in workers:
        lines.append(f"from app.workers import {w} as _w_{w}")
    for r in rules:
        lines.append(f"from app.rules import {r} as _r_{r}")
    for s in skills:
        lines.append(f"from app.skills import {s} as _s_{s}")
    lines.append("")
    lines.append("WORKER_FN = {" + ", ".join(f'"{w}": _w_{w}.run' for w in workers) + "}")
    lines.append("RULE_FN = {" + ", ".join(f'"{r}": _r_{r}.evaluate_rule' for r in rules) + "}")
    lines.append("SKILL_FN = {" + ", ".join(f'"{s}": _s_{s}.call' for s in skills) + "}")
    lines.append("")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# scaffolding files
# --------------------------------------------------------------------------- #
def _requirements(has_ai: bool) -> str:
    reqs = ["fastapi>=0.115", "uvicorn[standard]>=0.30", "pydantic>=2.7",
            "pydantic-settings>=2.3", "pytest>=8.0", "pytest-asyncio>=0.23"]
    if has_ai:
        reqs.insert(4, "httpx>=0.27")
    return "\n".join(reqs) + "\n"


def _makefile() -> str:
    return (
        ".DEFAULT_GOAL := help\n\n"
        "help:\n\t@echo 'setup | run | test'\n\n"
        "setup:\n\tpython3 -m venv .venv && .venv/bin/pip install -r requirements.txt\n\n"
        "run:\n\t.venv/bin/uvicorn app.main:app --reload --port 8000\n\n"
        "test:\n\t.venv/bin/pytest -q\n"
    )


def _readme(spec, graph, has_ai: bool) -> str:
    counts = {t: 0 for t in ("worker", "rule", "human", "trigger", "output", "skill")}
    for n in graph.nodes.values():
        counts[n.type] = counts.get(n.type, 0) + 1
    counts["skill"] = len(graph.skills)
    lines = [
        f"# {spec.meta.name}",
        "",
        f"> {spec.meta.tagline or spec.meta.description}",
        "",
        "Generated by **Sutradhar Studio**. This is a standalone, runnable agentic "
        "application — it does not depend on Sutradhar.",
        "",
        "## Architecture",
        "",
        f"- Framework: `{spec.technology.framework.value}`",
        f"- Workers: {counts['worker']} · Rules: {counts['rule']} · "
        f"Humans: {counts['human']} · Skills: {counts['skill']} · Outputs: {counts['output']}",
        f"- Stack: {', '.join(spec.technology.stack)}",
        "",
        "See [docs/architecture.md](docs/architecture.md) and [docs/decisions.md](docs/decisions.md).",
        "",
        "## Run",
        "",
        "```bash",
        "make setup",
        "make run     # http://localhost:8000/docs",
        "```",
        "",
        "Trigger a run:",
        "",
        "```bash",
        "curl -X POST http://localhost:8000/run -H 'content-type: application/json' \\",
        "  -d '{\"input\": {}}'",
        "```",
        "",
    ]
    if has_ai:
        lines += [
            "## Local AI (optional)",
            "",
            "AI workers run in **simulate** mode by default so the app works offline. To use "
            "real inference, install [Ollama](https://ollama.com), pull a model, and set "
            "`SIMULATE=false` in `.env`.",
            "",
        ]
    lines += ["## Tests", "", "```bash", "make test", "```", ""]
    return "\n".join(lines)


def _smoke_test(spec, graph) -> str:
    has_human = any(n.type == "human" for n in graph.nodes.values())
    trigger_input = "{}"
    # If the demo has an amount rule, seed a value so the run exercises a branch.
    if any(n.type == "rule" and "amount" in (n.config.get("expression") or "")
           for n in graph.nodes.values()):
        trigger_input = '{"amount": 75000}'
    assertion = (
        'assert result["status"] in ("completed", "awaiting_human")'
        if has_human
        else 'assert result["status"] == "completed"'
    )
    return (
        '"""Smoke tests (generated) — run in simulate mode, no Ollama required."""\n'
        "import app.main  # noqa: F401  (import must succeed)\n"
        "from app.orchestration import orchestrator\n\n\n"
        "async def test_app_imports():\n"
        "    assert app.main.app is not None\n\n\n"
        "async def test_workflow_runs():\n"
        f"    result = await orchestrator.run(trigger_input={trigger_input})\n"
        f"    {assertion}\n"
        '    assert result["events"]\n'
    )


def _architecture_doc(spec, graph) -> str:
    lines = [f"# {spec.meta.name} — Architecture", "",
             spec.requirement.goal or spec.meta.description, "", "## Concepts", ""]
    for n in graph.nodes.values():
        detail = ""
        if n.type == "worker":
            detail = f" ({n.config.get('worker_type', 'ai')})"
        if n.type == "rule":
            detail = f" — `{n.config.get('expression', '')}`"
        lines.append(f"- **{n.display_name}** — {n.type}{detail}")
    lines += ["", "## Flow", ""]
    for e in graph.edges:
        s = graph.nodes.get(e.source)
        t = graph.nodes.get(e.target)
        if s and t:
            lbl = f" [{e.kind}]" if e.kind != "flow" else ""
            lines.append(f"- {s.display_name} → {t.display_name}{lbl}")
    return "\n".join(lines) + "\n"


def _decisions_doc(spec) -> str:
    lines = [f"# {spec.meta.name} — Decision Record", ""]
    if not spec.decisions:
        lines.append("_No explicit architecture decisions were recorded._")
    for d in spec.decisions:
        lines += [f"## {d.topic}", "", f"**Decision:** {d.decision}", "", f"**Why:** {d.reason}", ""]
    return "\n".join(lines) + "\n"


def _security_doc(graph) -> str:
    high = [s for s in graph.skills.values() if s.get("risk") == "high"]
    lines = ["# Security Considerations (generated)", "",
             "Skills are classified by risk. High-risk skills are **disabled by default**.", ""]
    if high:
        lines.append("## High-risk skills")
        lines.append("")
        for s in high:
            lines.append(
                f"- **{s.get('display_name')}** — set `ALLOW_HIGH_RISK=true` to enable; "
                "requires human approval." if s.get("requires_approval")
                else f"- **{s.get('display_name')}** — set `ALLOW_HIGH_RISK=true` to enable."
            )
    else:
        lines.append("No high-risk skills are present in this project.")
    return "\n".join(lines) + "\n"
