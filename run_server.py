# TRACE: M0-FN-05 / M0-DES-05 -> docs/modules/M0-kernel-studio/functional.md
"""AIHR 本地服务启动入口（默认监听 http://127.0.0.1:8765）。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from aihr.app import create_app  # noqa: E402
from aihr.config import AIHRSettings  # noqa: E402

settings = AIHRSettings()
auto_seed = os.environ.get("AIHR_AUTO_SEED_DEMO", "1").strip() not in ("0", "false", "False")
app = create_app(settings, auto_seed_demo_data=auto_seed)

if __name__ == "__main__":
    uvicorn.run(app, host=settings.host, port=settings.port, log_level="info")
