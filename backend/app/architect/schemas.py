"""Strict per-stage output schemas. Each stage validates against one of these; a repair
pass re-asks the model with the validation error. Models emit *names*, never UUIDs —
the pipeline assembles the canonical spec (IDs, connections) deterministically.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class Responsibility(BaseModel):
    name: str
    description: str = ""


class FitOut(BaseModel):
    fit: str = "good"  # good | marginal | poor
    reason: str = ""
    recommendation: str = ""


class DecomposeOut(BaseModel):
    responsibilities: list[Responsibility] = Field(default_factory=list)


class Classification(BaseModel):
    responsibility: str
    component_type: str  # ai_worker | deterministic_worker | hybrid_worker | skill | rule | human | trigger | output
    reason: str = ""


class ClassifyOut(BaseModel):
    classifications: list[Classification] = Field(default_factory=list)


class GenWorker(BaseModel):
    name: str
    worker_type: str = "ai"  # ai | deterministic | hybrid
    responsibility: str = ""
    goal: str = ""
    category: str = "general"
    skills: list[str] = Field(default_factory=list)
    knowledge: list[str] = Field(default_factory=list)
    memory: str = "none"
    rules: list[str] = Field(default_factory=list)


class GenSkill(BaseModel):
    name: str
    capability: str = ""
    risk: str = "low"
    requires_approval: bool = False
    impl: str = "builtin"


class GenKnowledge(BaseModel):
    name: str
    source: str = "documents"
    description: str = ""


class GenRule(BaseModel):
    name: str
    expression: str = ""
    on_true: str | None = None
    on_false: str | None = None


class GenHuman(BaseModel):
    name: str
    actions: list[str] = Field(default_factory=lambda: ["approve", "reject"])
    description: str = ""
    resume: str | None = None


class GenTrigger(BaseModel):
    name: str
    kind: str = "manual"
    description: str = ""


class GenOutput(BaseModel):
    name: str
    format: str = "json"
    description: str = ""


class GenManager(BaseModel):
    name: str = "orchestrator"
    mode: str = "deterministic"
    strategy: str = "sequential"
    description: str = ""


class GenerateOut(BaseModel):
    trigger: GenTrigger | None = None
    manager: GenManager | None = None
    workers: list[GenWorker] = Field(default_factory=list)
    skills: list[GenSkill] = Field(default_factory=list)
    knowledge: list[GenKnowledge] = Field(default_factory=list)
    rules: list[GenRule] = Field(default_factory=list)
    humans: list[GenHuman] = Field(default_factory=list)
    outputs: list[GenOutput] = Field(default_factory=list)
    flow: list[list[str]] = Field(default_factory=list)  # ordered [source_name, target_name]


class FrameworkOut(BaseModel):
    framework: str = "custom-python"
    reason: str = ""


class TechnologyOut(BaseModel):
    stack: list[str] = Field(default_factory=list)
    output_profile: str = "backend-api"
    reason: str = ""


class ClarifyQuestion(BaseModel):
    question: str
    options: list[str] = Field(default_factory=list)
    priority: str = "medium"
    affects: str = ""


class ClarifyOut(BaseModel):
    questions: list[ClarifyQuestion] = Field(default_factory=list)
