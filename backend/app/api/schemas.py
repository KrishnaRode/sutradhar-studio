"""Request/response models for the HTTP API (thin — the canonical spec is the payload)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class CreateProjectRequest(BaseModel):
    name: str
    description: str = ""
    requirement: str = ""
    template: str | None = None


class UpdateMetaRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    tagline: str | None = None


class AddConceptRequest(BaseModel):
    type: str
    name: str
    payload: dict[str, Any] = {}


class ConnectRequest(BaseModel):
    source: str
    target: str
    kind: str = "flow"
    label: str | None = None


class LayoutRequest(BaseModel):
    layout: dict[str, dict[str, Any]]


class ModifyRequest(BaseModel):
    instruction: str


class AnswerRequest(BaseModel):
    answer: str


class SettingsPatch(BaseModel):
    patch: dict[str, Any]


class ModelOverridesRequest(BaseModel):
    overrides: dict[str, str]
