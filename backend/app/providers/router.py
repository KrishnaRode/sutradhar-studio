"""Task→model router. Never assumes a model exists; adapts to what is installed."""

from __future__ import annotations

from dataclasses import dataclass

from ..models.enums import TaskCategory
from .ollama import OllamaClient, OllamaModel

# Multimodal (vision) model families — never used as a fallback for text/code tasks.
_VISION_PREFIXES = ("qwen2.5vl", "qwen2-vl", "minicpm-v", "llama3.2-vision", "llava", "bakllava", "moondream")


def _is_vision(name: str) -> bool:
    base = name.split(":")[0]
    return any(base == p or name.startswith(p) for p in _VISION_PREFIXES)


# Ordered preferences per task category. The first *installed* match wins.
_PREFERENCES: dict[TaskCategory, list[str]] = {
    TaskCategory.FAST_CHAT: ["qwen3:8b", "qwen2.5:7b-instruct", "llama3.2:3b", "llama3.2"],
    TaskCategory.STRUCTURED_EXTRACTION: ["qwen2.5:7b-instruct", "qwen3:8b", "qwen3:14b"],
    TaskCategory.ARCHITECTURE_PLANNING: ["qwen3:14b", "qwen2.5:7b-instruct", "qwen3:8b"],
    TaskCategory.CODE_GENERATION: ["qwen3-coder", "devstral", "qwen3:14b", "qwen2.5-coder"],
    TaskCategory.CODE_REPAIR: ["qwen3-coder", "qwen3:14b", "qwen2.5:7b-instruct"],
    TaskCategory.EVALUATION: ["qwen2.5:7b-instruct", "qwen3:8b", "llama3.2:3b"],
    TaskCategory.SUMMARIZATION: ["llama3.2:3b", "qwen2.5:7b-instruct"],
}

# Larger reasoning/code families to prefer as a last-resort for heavy tasks.
_REASONING_HEAVY = {
    TaskCategory.ARCHITECTURE_PLANNING,
    TaskCategory.STRUCTURED_EXTRACTION,
    TaskCategory.CODE_GENERATION,
    TaskCategory.CODE_REPAIR,
    TaskCategory.EVALUATION,
}


@dataclass
class RouteChoice:
    task: TaskCategory
    model: str | None
    reason: str


class ModelRouter:
    def __init__(self, installed: list[OllamaModel], overrides: dict[str, str] | None = None):
        self.installed = installed
        self.names = [m.name for m in installed]
        self.overrides = overrides or {}

    @classmethod
    async def load(cls, overrides: dict[str, str] | None = None) -> ModelRouter:
        try:
            installed = await OllamaClient().list_models()
        except Exception:  # noqa: BLE001
            installed = []
        return cls(installed, overrides)

    def resolve(self, task: TaskCategory) -> RouteChoice:
        # Explicit user override wins if it is actually installed.
        override = self.overrides.get(task.value)
        if override and self._match(override):
            return RouteChoice(task, self._match(override), "user override")

        for pref in _PREFERENCES[task]:
            match = self._match(pref)
            if match:
                return RouteChoice(task, match, f"preferred model '{pref}' is installed")

        # Fall back to any installed model, biased by task weight.
        fallback = self._best_fallback(task)
        if fallback:
            return RouteChoice(task, fallback, "no preferred model installed; using best available")
        return RouteChoice(task, None, "no models installed — pull one with `ollama pull`")

    def routing_table(self) -> list[RouteChoice]:
        return [self.resolve(t) for t in TaskCategory]

    def smallest(self) -> str | None:
        """The smallest installed model — fastest for light stages (clarify, summaries)."""
        if not self.installed:
            return None
        return min(self.installed, key=lambda m: m.size).name

    def vision_model(self) -> str | None:
        """First installed multimodal (vision) model, if any. Prefer more accurate models."""
        prefs = ["qwen2.5vl", "qwen2-vl", "minicpm-v", "llama3.2-vision", "llava", "bakllava", "moondream"]
        for pref in prefs:
            for name in self.names:
                if name.split(":")[0] == pref or name.startswith(pref):
                    return name
        return None

    def _match(self, pref: str) -> str | None:
        # Exact match first, then prefix (so 'qwen3-coder' matches 'qwen3-coder:latest').
        for name in self.names:
            if name == pref:
                return name
        for name in self.names:
            base = name.split(":")[0]
            if base == pref or name.startswith(pref):
                return name
        return None

    def _best_fallback(self, task: TaskCategory) -> str | None:
        if not self.installed:
            return None
        # Text/code tasks must never fall back to a vision model.
        candidates = [m for m in self.installed if not _is_vision(m.name)] or self.installed
        heavy = task in _REASONING_HEAVY
        # For heavy tasks prefer the largest model; for chat prefer a mid/small one.
        ordered = sorted(candidates, key=lambda m: m.size, reverse=heavy)
        return ordered[0].name
