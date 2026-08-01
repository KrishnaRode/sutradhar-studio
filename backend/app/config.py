"""Application configuration and filesystem layout.

Everything Sutradhar stores lives under ``SUTRADHAR_HOME`` (default ``~/.sutradhar``).
This module is the single place that knows the on-disk layout; other modules ask it
for paths rather than constructing them.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SUTRADHAR_", env_file=".env", extra="ignore")

    home: Path = Path.home() / ".sutradhar"
    ollama_base_url: str = "http://localhost:11434"
    cors_origins: str = "http://localhost:3000"
    # Bounds so a single project can never take down the machine.
    architect_stage_timeout: int = 180
    request_timeout: int = 240

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    # --- filesystem layout -------------------------------------------------
    @property
    def db_path(self) -> Path:
        return self.home / "sutradhar.db"

    @property
    def config_dir(self) -> Path:
        return self.home / "config"

    @property
    def cache_dir(self) -> Path:
        return self.home / "cache"

    @property
    def templates_dir(self) -> Path:
        return self.home / "templates"

    @property
    def vectors_dir(self) -> Path:
        return self.home / "vectors"

    @property
    def libraries_dir(self) -> Path:
        return self.home / "libraries"

    @property
    def projects_dir(self) -> Path:
        return self.home / "projects"

    def project_dir(self, project_id: str) -> Path:
        return self.projects_dir / project_id

    def ensure_layout(self) -> None:
        for p in (
            self.home,
            self.config_dir,
            self.cache_dir,
            self.templates_dir,
            self.vectors_dir,
            self.libraries_dir,
            self.projects_dir,
        ):
            p.mkdir(parents=True, exist_ok=True)

    def ensure_project_layout(self, project_id: str) -> Path:
        root = self.project_dir(project_id)
        for sub in ("uploads", "workspace", "generated", "exports", "runs"):
            (root / sub).mkdir(parents=True, exist_ok=True)
        return root


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    # Expand a leading ~ if provided via env.
    s.home = Path(str(s.home)).expanduser()
    return s
