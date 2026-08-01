"""System + provider endpoints: health, Ollama status/models, hardware, router."""

from __future__ import annotations

from fastapi import APIRouter

from .. import __version__
from ..providers.hardware import detect_hardware, fits_in_memory
from ..providers.ollama import OllamaClient
from ..providers.router import ModelRouter
from ..settings.service import SettingsService
from ..storage.db import session_scope

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "version": __version__, "product": "Sutradhar Studio"}


providers = APIRouter(prefix="/api/providers", tags=["providers"])


@providers.get("/ollama/status")
async def ollama_status() -> dict:
    status = await OllamaClient().status()
    profile = detect_hardware()
    models = []
    for m in status.models:
        ok, warn = fits_in_memory(m.size, profile)
        models.append({
            "name": m.name, "size": m.size, "family": m.family,
            "parameter_size": m.parameter_size, "quantization": m.quantization,
            "fits": ok, "warning": warn,
        })
    return {
        "running": status.running,
        "base_url": status.base_url,
        "version": status.version,
        "error": status.error,
        "models": models,
        "has_models": len(models) > 0,
    }


@providers.get("/ollama/models")
async def ollama_models() -> dict:
    models = await OllamaClient().list_models()
    return {"models": [m.__dict__ for m in models]}


@providers.get("/hardware")
async def hardware() -> dict:
    p = detect_hardware()
    return {"total_ram_gb": p.total_ram_gb, "profile": p.profile,
            "suggested_tier": p.suggested_tier, "warning": p.warning}


@providers.get("/router")
async def routing_table() -> dict:
    with session_scope() as s:
        overrides = SettingsService(s).model_overrides()
    mr = await ModelRouter.load(overrides)
    return {
        "table": [{"task": c.task.value, "model": c.model, "reason": c.reason}
                  for c in mr.routing_table()],
        "installed": mr.names,
    }
