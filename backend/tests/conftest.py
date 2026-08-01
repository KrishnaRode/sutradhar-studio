"""Test fixtures — isolate SUTRADHAR_HOME to a temp dir so tests never touch real data."""

from __future__ import annotations

import os
import tempfile

import pytest

# Point the app at a throwaway home BEFORE any app import reads settings.
_TMP = tempfile.mkdtemp(prefix="sutradhar-test-")
os.environ["SUTRADHAR_HOME"] = _TMP


@pytest.fixture(scope="session", autouse=True)
def _init():
    from app.config import get_settings
    from app.storage.db import init_db

    get_settings.cache_clear()
    init_db()
    yield


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c
