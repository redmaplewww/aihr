# TRACE: M0-FN-04 / M0-FN-05 / M0-DES-04 / M0-DES-05 -> docs/modules/M0-kernel-studio/functional.md
"""AIHR FastAPI 薄装配器：挂载内核异常处理、M0..M10 路由、只读端口与前端静态托管。"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from aihr.config import AIHRSettings
from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot, HandoffPreconditionError
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.llm_gateway import OpenAICompatibleGateway
from aihr.kernel.registry import ModuleRegistry
from aihr.kernel.security import TokenSecurityError
from aihr.modules import load_all_business_descriptors
from aihr.modules.m0_studio.router import build_m0_router


def create_app(
    settings: AIHRSettings | None = None,
    *,
    mount_business_modules: bool = True,
    llm_gateway: OpenAICompatibleGateway | None = None,
    auto_seed_demo_data: bool = False,
) -> FastAPI:
    cfg = settings or AIHRSettings()
    app = FastAPI(title="AIHR 招聘工作流总台", version="2.0.0")

    kernel = SQLiteKernel(cfg.db_path)
    depot = EnvelopeDepot(kernel, token_secret=cfg.token_secret)
    handoff_bus = HandoffBus(kernel)
    registry = ModuleRegistry()
    gateway = llm_gateway or OpenAICompatibleGateway(
        api_key=cfg.llm_api_key,
        base_url=cfg.llm_base_url,
        model=cfg.llm_model,
    )

    app.state.settings = cfg
    app.state.kernel = kernel
    app.state.depot = depot
    app.state.handoff_bus = handoff_bus
    app.state.registry = registry
    app.state.llm_gateway = gateway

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

    if mount_business_modules:
        for desc in load_all_business_descriptors():
            registry.register_and_mount(desc, app, kernel, depot, handoff_bus)
        if auto_seed_demo_data:
            from aihr.modules.m0_studio.seed_data import seed_realistic_demo_dataset

            seed_realistic_demo_dataset(app, force=False)

    dist_dir = Path(cfg.frontend_dist)
    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend_assets")

    index_file = dist_dir / "index.html"

    @app.get("/")
    @app.get("/studio")
    @app.get("/studio/{subpath:path}")
    @app.get("/apply/{job_slug}")
    @app.get("/exam/{token}")
    @app.get("/interview/{token}")
    def serve_studio(subpath: str = "", job_slug: str = "", token: str = ""):
        # TRACE: M0-FN-05 -> SPA 路由托管（含公开投递、18 分钟笔试与免摄像头面试）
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
