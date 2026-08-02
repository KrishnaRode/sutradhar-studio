"""The canonical project specification.

``ProjectSpec`` is the single source of truth. The visual canvas, the execution graph,
and any generated repository are all projections of this model. It serializes to
``project.sutradhar.json`` and is mirrored (as versioned snapshots) in SQLite.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from .enums import (
    ConceptType,
    ConnectionKind,
    Framework,
    KnowledgeSource,
    ManagerMode,
    MemoryScope,
    OutputFormat,
    OutputProfile,
    RiskTier,
    SkillImpl,
    TriggerKind,
    ValidationSeverity,
    WorkerType,
)

SCHEMA_VERSION = "1.0"


def _uuid() -> str:
    return str(uuid4())


def _now() -> str:
    return datetime.now(UTC).isoformat()


# --------------------------------------------------------------------------- #
# Shared building blocks
# --------------------------------------------------------------------------- #
class Brain(BaseModel):
    """Model configuration for AI / hybrid concepts."""

    provider: str = "ollama"
    model: str | None = None
    temperature: float = 0.2
    context_size: int = 8192
    reasoning_mode: str = "off"  # off | light | deep
    structured_output: dict[str, Any] | None = None
    system_instruction: str | None = None
    max_iterations: int = 4
    timeout: int = 120
    fallback_model: str | None = None
    retry_attempts: int = 2


class IOContract(BaseModel):
    schema_: dict[str, Any] | None = Field(default=None, alias="schema")
    required: list[str] = Field(default_factory=list)
    optional: list[str] = Field(default_factory=list)
    format: str | None = None
    validation: str = "lenient"  # strict | lenient
    example: dict[str, Any] | None = None

    model_config = {"populate_by_name": True}


class Evaluation(BaseModel):
    success_criteria: list[str] = Field(default_factory=list)
    confidence: bool = False
    quality_checks: list[str] = Field(default_factory=list)
    deterministic_assertions: list[str] = Field(default_factory=list)
    llm_eval: bool = False
    human_eval: bool = False
    retry_trigger: str | None = None


class Communication(BaseModel):
    callable_by: list[str] = Field(default_factory=list)
    sends_to: list[str] = Field(default_factory=list)
    can_invoke: list[str] = Field(default_factory=list)
    parallel: bool = False


class ConceptBase(BaseModel):
    id: str = Field(default_factory=_uuid)
    type: ConceptType
    name: str
    display_name: str = ""
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    icon: str | None = None

    def with_defaults(self) -> ConceptBase:
        if not self.display_name:
            self.display_name = self.name.replace("_", " ").title()
        return self


# --------------------------------------------------------------------------- #
# The eight concept types
# --------------------------------------------------------------------------- #
class Manager(ConceptBase):
    type: ConceptType = ConceptType.MANAGER
    mode: ManagerMode = ManagerMode.DETERMINISTIC
    strategy: str = "sequential"  # sequential | routing | delegation | loop
    brain: Brain | None = None


class Worker(ConceptBase):
    type: ConceptType = ConceptType.WORKER
    worker_type: WorkerType = WorkerType.AI
    responsibility: str = ""
    goal: str = ""
    category: str = "general"
    brain: Brain | None = None
    skills: list[str] = Field(default_factory=list)
    knowledge: list[str] = Field(default_factory=list)
    memory: MemoryScope = MemoryScope.NONE
    rules: list[str] = Field(default_factory=list)
    communication: Communication = Field(default_factory=Communication)
    inputs: IOContract = Field(default_factory=IOContract)
    outputs: IOContract = Field(default_factory=IOContract)
    evaluation: Evaluation = Field(default_factory=Evaluation)


class Skill(ConceptBase):
    type: ConceptType = ConceptType.SKILL
    capability: str = ""
    risk: RiskTier = RiskTier.LOW
    requires_approval: bool = False
    impl: SkillImpl = SkillImpl.BUILTIN
    timeout: int = 30
    retry_attempts: int = 1
    permissions: list[str] = Field(default_factory=list)
    dry_run_supported: bool = False


class Knowledge(ConceptBase):
    type: ConceptType = ConceptType.KNOWLEDGE
    source: KnowledgeSource = KnowledgeSource.DOCUMENTS
    retrieval_strategy: str = "similarity"
    top_k: int = 5
    similarity_threshold: float = 0.3
    citations: bool = False


class Rule(ConceptBase):
    type: ConceptType = ConceptType.RULE
    expression: str = ""
    branch_true: str | None = None
    branch_false: str | None = None


class Human(ConceptBase):
    type: ConceptType = ConceptType.HUMAN
    actions: list[str] = Field(default_factory=lambda: ["approve", "reject"])
    resume_target: str | None = None


class Trigger(ConceptBase):
    type: ConceptType = ConceptType.TRIGGER
    kind: TriggerKind = TriggerKind.MANUAL


class Output(ConceptBase):
    type: ConceptType = ConceptType.OUTPUT
    format: OutputFormat = OutputFormat.JSON


class Connection(BaseModel):
    id: str = Field(default_factory=_uuid)
    source: str
    target: str
    kind: ConnectionKind = ConnectionKind.FLOW
    label: str | None = None


class LayoutEntry(BaseModel):
    x: float = 0.0
    y: float = 0.0
    collapsed: bool = True


# --------------------------------------------------------------------------- #
# Requirement / technology / validation / version
# --------------------------------------------------------------------------- #
class RequirementSpec(BaseModel):
    raw: str = ""
    goal: str = ""
    users: list[str] = Field(default_factory=list)
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)
    business_rules: list[str] = Field(default_factory=list)
    data_sources: list[str] = Field(default_factory=list)
    integrations: list[str] = Field(default_factory=list)
    constraints: dict[str, Any] = Field(default_factory=dict)
    human_approvals: list[str] = Field(default_factory=list)
    persistence: list[str] = Field(default_factory=list)
    deployment: str = "backend-api"
    interface: str = ""
    uncertainties: list[str] = Field(default_factory=list)


class Technology(BaseModel):
    framework: Framework = Framework.CUSTOM_PYTHON
    framework_reason: str = ""
    stack: list[str] = Field(default_factory=lambda: ["fastapi", "pydantic", "sqlite", "ollama"])
    output_profile: OutputProfile = OutputProfile.BACKEND_API


class Decision(BaseModel):
    topic: str
    decision: str
    reason: str


class ValidationIssue(BaseModel):
    severity: ValidationSeverity
    code: str
    message: str
    concept_id: str | None = None
    suggestion: str | None = None


class ValidationResult(BaseModel):
    status: str = "unknown"  # ok | warnings | errors | unknown
    issues: list[ValidationIssue] = Field(default_factory=list)
    ran_at: str | None = None


class Concepts(BaseModel):
    managers: list[Manager] = Field(default_factory=list)
    workers: list[Worker] = Field(default_factory=list)
    skills: list[Skill] = Field(default_factory=list)
    knowledge: list[Knowledge] = Field(default_factory=list)
    rules: list[Rule] = Field(default_factory=list)
    humans: list[Human] = Field(default_factory=list)
    triggers: list[Trigger] = Field(default_factory=list)
    outputs: list[Output] = Field(default_factory=list)

    def all_ids(self) -> set[str]:
        ids: set[str] = set()
        for group in self._groups():
            ids.update(c.id for c in group)
        return ids

    def by_id(self, cid: str) -> ConceptBase | None:
        for group in self._groups():
            for c in group:
                if c.id == cid:
                    return c
        return None

    def count(self) -> int:
        return sum(len(g) for g in self._groups())

    def _groups(self) -> list[list[Any]]:
        return [
            self.managers,
            self.workers,
            self.skills,
            self.knowledge,
            self.rules,
            self.humans,
            self.triggers,
            self.outputs,
        ]


class Meta(BaseModel):
    name: str = "Untitled Project"
    slug: str = "untitled-project"
    description: str = ""
    tagline: str = ""
    created_at: str = Field(default_factory=_now)
    updated_at: str = Field(default_factory=_now)


class VersionInfo(BaseModel):
    number: int = 1
    name: str = "initial"
    notes: str = ""
    parent: int | None = None


class ProjectSpec(BaseModel):
    """Portable, versioned, schema-validated project contract."""

    schema_version: str = SCHEMA_VERSION
    id: str = Field(default_factory=_uuid)
    meta: Meta = Field(default_factory=Meta)
    requirement: RequirementSpec = Field(default_factory=RequirementSpec)
    concepts: Concepts = Field(default_factory=Concepts)
    connections: list[Connection] = Field(default_factory=list)
    layout: dict[str, LayoutEntry] = Field(default_factory=dict)
    technology: Technology = Field(default_factory=Technology)
    tests: list[dict[str, Any]] = Field(default_factory=list)
    decisions: list[Decision] = Field(default_factory=list)
    validation: ValidationResult = Field(default_factory=ValidationResult)
    version: VersionInfo = Field(default_factory=VersionInfo)
    # Architect's judgement on whether an agentic workflow is the right shape at all.
    fit: dict[str, Any] | None = None

    def touch(self) -> None:
        self.meta.updated_at = _now()
