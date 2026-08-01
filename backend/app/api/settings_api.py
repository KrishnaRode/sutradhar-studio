"""Settings endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from ..settings.service import SettingsService
from ..storage.db import session_scope
from .schemas import ModelOverridesRequest, SettingsPatch

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
async def get_settings_endpoint() -> dict:
    with session_scope() as s:
        return SettingsService(s).get()


@router.put("")
async def update_settings(req: SettingsPatch) -> dict:
    with session_scope() as s:
        return SettingsService(s).update(req.patch)


@router.put("/models")
async def set_model_overrides(req: ModelOverridesRequest) -> dict:
    with session_scope() as s:
        return SettingsService(s).set_model_overrides(req.overrides)
