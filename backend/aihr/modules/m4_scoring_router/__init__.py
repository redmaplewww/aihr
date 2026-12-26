# TRACE: M4-FN-01..04 / M4-DES-01..04 -> docs/modules/M4-scoring-router/functional.md
"""M4 模块入口：挂载六维均衡打分与防偏科路由服务，订阅 forensics.completed。"""

from __future__ import annotations

from fastapi import FastAPI

from aihr.config import AIHRSettings
from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import HandoffEventType
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.llm_gateway import OpenAICompatibleGateway
from aihr.kernel.registry import AIHRModuleDescriptor

from .router import build_m4_router
from .service import ScoringRouterService


def mount_m4(
    app: FastAPI,
    kernel: SQLiteKernel,
    depot: EnvelopeDepot,
    handoff_bus: HandoffBus,
) -> None:
    cfg: AIHRSettings = getattr(app.state, "settings", AIHRSettings())
    gateway = getattr(app.state, "llm_gateway", None) or OpenAICompatibleGateway(
        api_key=cfg.llm_api_key,
        base_url=cfg.llm_base_url,
        model=cfg.llm_model,
    )
    service = ScoringRouterService(kernel, depot, handoff_bus, gateway)
    handoff_bus.subscribe(HandoffEventType.FORENSICS_COMPLETED, "M4", service.on_forensics_completed)
    app.state.m4_service = service
    app.include_router(build_m4_router(service))


def get_descriptor() -> AIHRModuleDescriptor:
    return AIHRModuleDescriptor(
        module_id="M4",
        title="六维均衡打分与初筛分流",
        short_summary="原文引证强校验降档，六维防失衡（单维 ≤25%、扣分递减、无仓平滑重归一）与五向分流。",
        depends_on_modules=["M0", "M1", "M2", "M3"],
        upstream_envelopes=["BlueprintSnapshot", "ParsedResumeEnvelope", "ForensicLedgerEnvelope"],
        produced_envelope="ScoringRouteEnvelope",
        subscribed_events=["forensics.completed"],
        emitted_events=["scoring.routed"],
        doc_path="docs/modules/M4-scoring-router/functional.md",
        demo_ids=["M4-DEMO-01", "M4-DEMO-02", "M4-DEMO-03"],
        order=6,
        mount=mount_m4,
    )
