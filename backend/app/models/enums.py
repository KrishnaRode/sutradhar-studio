"""Enumerations shared across the canonical spec and the architect pipeline.

The user-facing vocabulary is deliberately *not* "node". These enums encode the eight
first-class concept types and their variants.
"""

from __future__ import annotations

from enum import Enum


class ConceptType(str, Enum):
    MANAGER = "manager"
    WORKER = "worker"
    SKILL = "skill"
    KNOWLEDGE = "knowledge"
    RULE = "rule"
    HUMAN = "human"
    TRIGGER = "trigger"
    OUTPUT = "output"


class WorkerType(str, Enum):
    AI = "ai"
    DETERMINISTIC = "deterministic"
    HYBRID = "hybrid"


class ManagerMode(str, Enum):
    DETERMINISTIC = "deterministic"
    AI = "ai"
    HYBRID = "hybrid"


class RiskTier(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class SkillImpl(str, Enum):
    BUILTIN = "builtin"
    PYTHON = "python"
    API = "api"


class KnowledgeSource(str, Enum):
    DOCUMENTS = "documents"
    VECTOR = "vector"
    DB = "db"
    API = "api"
    REPO = "repo"
    MARKDOWN = "markdown"
    MEMORY = "memory"


class MemoryScope(str, Enum):
    NONE = "none"
    EXECUTION = "execution"
    SESSION = "session"
    PROJECT = "project"
    PERSISTENT = "persistent"


class TriggerKind(str, Enum):
    MANUAL = "manual"
    FILE_UPLOAD = "file-upload"
    API = "api"
    SCHEDULE = "schedule"
    WEBHOOK = "webhook"
    FOLDER_WATCH = "folder-watch"
    DB = "db"
    EMAIL = "email"
    QUEUE = "queue"


class OutputFormat(str, Enum):
    CHAT = "chat"
    MARKDOWN = "markdown"
    JSON = "json"
    CSV = "csv"
    PDF = "pdf"
    DOCX = "docx"
    PPTX = "pptx"
    XLSX = "xlsx"
    EMAIL = "email"
    API = "api"
    DB = "db"
    FILE = "file"
    ZIP = "zip"


class ConnectionKind(str, Enum):
    FLOW = "flow"
    RETRY = "retry"
    ERROR = "error"
    APPROVAL = "approval"
    PARALLEL = "parallel"


class Framework(str, Enum):
    CUSTOM_PYTHON = "custom-python"
    STATE_MACHINE = "state-machine"
    LANGGRAPH = "langgraph"
    SEQUENTIAL = "sequential"
    EVENT_DRIVEN = "event-driven"
    QUEUE = "queue"


class OutputProfile(str, Enum):
    BACKEND_API = "backend-api"
    CLI = "cli"
    FULLSTACK = "fullstack"
    AUTOMATION = "automation"


class TaskCategory(str, Enum):
    FAST_CHAT = "fast_chat"
    STRUCTURED_EXTRACTION = "structured_extraction"
    ARCHITECTURE_PLANNING = "architecture_planning"
    CODE_GENERATION = "code_generation"
    CODE_REPAIR = "code_repair"
    EVALUATION = "evaluation"
    SUMMARIZATION = "summarization"


class ValidationSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
