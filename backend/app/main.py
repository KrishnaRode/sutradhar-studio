"""Sutradhar Studio backend — application entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .api import (
    architect,
    generation_api,
    projects,
    runs_api,
    settings_api,
    system,
    templates_api,
)
from .config import get_settings
from .storage.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_settings().ensure_layout()
    init_db()
    yield


app = FastAPI(
    title="Sutradhar Studio",
    description="Local AI solution architect for production-ready agentic applications.",
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system.router)
app.include_router(system.providers)
app.include_router(settings_api.router)
app.include_router(projects.router)
app.include_router(architect.router)
app.include_router(templates_api.router)
app.include_router(runs_api.project_runs)
app.include_router(runs_api.runs)
app.include_router(generation_api.router)


@app.get("/")
async def root() -> dict:
    return {"product": "Sutradhar Studio", "version": __version__, "docs": "/docs"}
