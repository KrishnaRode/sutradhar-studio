"""Settings service — a single JSON-backed app settings document."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from ..storage.orm import SettingRow

_KEY = "app"

_DEFAULTS: dict[str, Any] = {
    "theme": "dark",  # dark | light | system
    "reduced_motion": False,
    "privacy": {"telemetry": False, "local_only": True},
    "panels": {"inspector": True, "dock": True, "minimap": True},
    "model_overrides": {},  # task_category -> model name
    "advanced_mode": False,
}


class SettingsService:
    def __init__(self, session: Session):
        self.session = session

    def get(self) -> dict[str, Any]:
        row = self.session.get(SettingRow, _KEY)
        if row is None:
            return dict(_DEFAULTS)
        return {**_DEFAULTS, **row.value_json}

    def update(self, patch: dict[str, Any]) -> dict[str, Any]:
        current = self.get()
        merged = _deep_merge(current, patch)
        row = self.session.get(SettingRow, _KEY)
        if row is None:
            row = SettingRow(key=_KEY, value_json=merged)
            self.session.add(row)
        else:
            row.value_json = merged
        self.session.flush()
        return merged

    def model_overrides(self) -> dict[str, str]:
        return self.get().get("model_overrides", {})

    def set_model_overrides(self, overrides: dict[str, str]) -> dict[str, Any]:
        return self.update({"model_overrides": overrides})


def _deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in patch.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out
