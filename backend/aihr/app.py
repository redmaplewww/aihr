# TRACE: M0-FN-04 / M0-FN-05 / M0-DES-04 / M0-DES-05 -> docs/modules/M0-kernel-studio/functional.md
"""AIHR FastAPI 薄装配器：挂载内核异常处理、M0 路由与前端静态托管。"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from aihr.config import AIHRSettings
from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot, HandoffPreconditionError
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.registry import ModuleRegistry
from aihr.kernel.security import TokenSecurityError
from aihr.modules.m0_studio.router import build_m0_router


def create_app(settings: AIHRSettings | None = None) -> FastAPI:
    cfg = settings or AIHRSettings()
    app = FastAPI(title="AIHR 招聘工作流总台", version="0.2.0")

    kernel = SQLiteKernel(cfg.db_path)
    depot = EnvelopeDepot(kernel, token_secret=cfg.token_secret)
    handoff_bus = HandoffBus(kernel)
    registry = ModuleRegistry()

    app.state.settings = cfg
    app.state.kernel = kernel
    app.state.depot = depot
    app.state.handoff_bus = handoff_bus
    app.state.registry = registry

    @app.exception_handler(HandoffPreconditionError)
    async def _handoff_precondition_handler(_req: Request, exc: HandoffPreconditionError) -> JSONResponse:
        # TRACE: M0-FN-04 -> 前置交接未就绪统一返回 HTTP 409 Conflict
        return JSONResponse(status_code=409, content=exc.to_dict())

    @app.exception_handler(TokenSecurityError)
    async def _token_security_handler(_req: Request, exc: TokenSecurityError) -> JSONResponse:
        # TRACE: M0-FN-03 -> 令牌篡改/过期/跨用途混用统一返回 HTTP 403
        return JSONResponse(
            status_code=403,
            content={"error_code": "TOKEN_SECURITY_ERROR", "detail": str(exc)},
        )

    app.include_router(build_m0_router(cfg, kernel, depot, handoff_bus, registry))

    dist_dir = Path(cfg.frontend_dist)
    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend_assets")

    index_file = dist_dir / "index.html"

    @app.get("/")
    @app.get("/studio")
    @app.get("/studio/{subpath:path}")
    def serve_studio(subpath: str = ""):
        # TRACE: M0-FN-05 -> SPA 路由托管
        if index_file.is_file():
            return FileResponse(str(index_file))
        return JSONResponse(
            status_code=200,
            content={
                "message": "AIHR 招聘工作流总台后端已运行（前端尚未构建 dist）",
                "api_docs": "/docs",
                "topology": "/api/m0/topology",
            },
        )

    return app
