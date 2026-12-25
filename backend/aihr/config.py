# TRACE: M0-FN-02 / M0-FN-03 / M0-DES-02 -> docs/modules/M0-kernel-studio/functional.md
"""运行时环境配置（零明文密钥入库，所有生产密钥均由环境变量注入）。"""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_DEV_SECRET = secrets.token_urlsafe(32)


@dataclass(frozen=True)
class AIHRSettings:
    """AIHR 应用运行配置。"""

    db_path: Path = field(
        default_factory=lambda: Path(os.environ.get("AIHR_DB_PATH", str(PROJECT_ROOT / "data" / "aihr.sqlite3")))
    )
    token_secret: str = field(
        default_factory=lambda: os.environ.get("AIHR_TOKEN_SECRET", _DEFAULT_DEV_SECRET)
    )
    llm_api_key: str = field(default_factory=lambda: os.environ.get("AIHR_LLM_API_KEY", ""))
    llm_base_url: str = field(
        default_factory=lambda: os.environ.get("AIHR_LLM_BASE_URL", "https://api.openai.com/v1")
    )
    llm_model: str = field(default_factory=lambda: os.environ.get("AIHR_LLM_MODEL", ""))
    host: str = field(default_factory=lambda: os.environ.get("AIHR_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.environ.get("AIHR_PORT", "8765")))
    frontend_dist: Path = field(default_factory=lambda: PROJECT_ROOT / "frontend" / "dist")

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_api_key.strip() and self.llm_model.strip())
