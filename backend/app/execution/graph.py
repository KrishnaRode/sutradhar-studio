"""Compile a :class:`ProjectSpec` into a canonical execution graph.

The execution graph is deliberately independent of the visual canvas: Skills and
Knowledge are *attached* to Workers (looked up on demand), not flow nodes. Flow nodes are
Triggers, Managers, Workers, Rules, Humans and Outputs, connected by the spec's
connections. Framework adapters (custom-python, LangGraph, …) would compile *from* this
same model.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..models.enums import ConceptType
from ..models.spec import ProjectSpec

# Concept types that participate in the execution flow (skills/knowledge attach to workers).
FLOW_TYPES = {
    ConceptType.TRIGGER,
    ConceptType.MANAGER,
    ConceptType.WORKER,
    ConceptType.RULE,
    ConceptType.HUMAN,
    ConceptType.OUTPUT,
}


@dataclass
class ExecNode:
    id: str
    type: str
    name: str
    display_name: str
    config: dict = field(default_factory=dict)


@dataclass
class ExecEdge:
    source: str
    target: str
    kind: str
    label: str | None = None


@dataclass
class ExecGraph:
    nodes: dict[str, ExecNode]
    edges: list[ExecEdge]
    entries: list[str]
    # attachments looked up by workers
    skills: dict[str, dict]
    knowledge: dict[str, dict]

    def successors(self, node_id: str, kinds: set[str] | None = None) -> list[ExecEdge]:
        return [
            e
            for e in self.edges
            if e.source == node_id and (kinds is None or e.kind in kinds)
        ]

    def flow_successors(self, node_id: str) -> list[ExecEdge]:
        return self.successors(node_id, {"flow", "approval", "parallel"})


def compile_graph(spec: ProjectSpec) -> ExecGraph:
    nodes: dict[str, ExecNode] = {}
    for concept in _flow_concepts(spec):
        nodes[concept.id] = ExecNode(
            id=concept.id,
            type=concept.type.value,
            name=concept.name,
            display_name=concept.display_name,
            config=_node_config(concept),
        )

    edges = [
        ExecEdge(source=c.source, target=c.target, kind=c.kind.value, label=c.label)
        for c in spec.connections
        if c.source in nodes and c.target in nodes
    ]

    incoming = {nid: 0 for nid in nodes}
    for e in edges:
        if e.kind in ("flow", "approval", "parallel"):
            incoming[e.target] = incoming.get(e.target, 0) + 1

    # Entry points: triggers first; else any flow node with no incoming flow edge.
    triggers = [n.id for n in nodes.values() if n.type == "trigger"]
    entries = triggers or [nid for nid, deg in incoming.items() if deg == 0] or list(nodes)[:1]

    skills = {s.id: s.model_dump(mode="json") for s in spec.concepts.skills}
    knowledge = {k.id: k.model_dump(mode="json") for k in spec.concepts.knowledge}

    return ExecGraph(nodes=nodes, edges=edges, entries=entries, skills=skills, knowledge=knowledge)


def _flow_concepts(spec: ProjectSpec):
    groups = [
        spec.concepts.triggers,
        spec.concepts.managers,
        spec.concepts.workers,
        spec.concepts.rules,
        spec.concepts.humans,
        spec.concepts.outputs,
    ]
    for g in groups:
        yield from g


def _node_config(concept) -> dict:
    d = concept.model_dump(mode="json")
    # Keep only what the engine needs at runtime.
    keep = {
        "worker_type", "goal", "responsibility", "brain", "skills", "knowledge", "memory",
        "mode", "strategy", "expression", "branch_true", "branch_false", "actions",
        "resume_target", "kind", "format", "risk", "requires_approval", "capability",
    }
    return {k: v for k, v in d.items() if k in keep}
