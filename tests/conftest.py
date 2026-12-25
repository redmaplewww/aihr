# TRACE: M0-TC-01..05 -> docs/modules/M0-kernel-studio/implementation.md
"""AIHR 测试公共夹具：隔离临时 SQLite 数据库与 FastAPI TestClient。"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from aihr.app import create_app
from aihr.config import AIHRSettings


@pytest.fixture()
def tmp_settings(tmp_path: Path) -> AIHRSettings:
    return AIHRSettings(
        db_path=tmp_path / "test_aihr.sqlite3",
        token_secret="unit-test-hmac-secret-do-not-use-in-prod",
        llm_api_key="",
        llm_model="",
    )


@pytest.fixture()
def client(tmp_settings: AIHRSettings) -> TestClient:
    app = create_app(tmp_settings)
    with TestClient(app) as test_client:
        yield test_client
