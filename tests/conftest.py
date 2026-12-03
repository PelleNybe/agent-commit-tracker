from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app


@pytest.fixture(autouse=True)
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Isolate environment variables, settings cache, and SQLite DB per test."""
    db_file = tmp_path / "test_metrics.db"
    monkeypatch.setenv("DB_PATH", str(db_file))
    monkeypatch.delenv("METRICS_API_KEY", raising=False)
    monkeypatch.delenv("GITHUB_WEBHOOK_SECRET", raising=False)
    monkeypatch.delenv("GITHUB_MARKETPLACE_WEBHOOK_SECRET", raising=False)
    monkeypatch.delenv("GITHUB_APP_ID", raising=False)
    monkeypatch.delenv("GITHUB_PRIVATE_KEY", raising=False)
    get_settings.cache_clear()
    yield db_file
    get_settings.cache_clear()


@pytest.fixture
def client(isolated_env: Path) -> Iterator[TestClient]:
    """Provide a TestClient with initialized lifespan (DB schema ready)."""
    with TestClient(app) as test_client:
        yield test_client
