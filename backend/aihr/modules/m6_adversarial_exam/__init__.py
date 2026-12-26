# TRACE: M6-FN-01..04 / M6-DES-01..04 -> docs/modules/M6-adversarial-exam/functional.md
"""M6 模块入口：挂载 18 分钟轻量实战笔试服务。"""

from __future__ import annotations

from fastapi import FastAPI

from aihr.config import AIHRSettings
from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.llm_gateway import OpenAICompatibleGateway
from aihr.kernel.registry import AIHRModuleDescriptor

from .router import build_m6_router
from .service import ExamService


def mount_m6(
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
    service = ExamService(kernel, depot, handoff_bus, gateway)
    app.state.m6_service = service
    app.include_router(build_m6_router(service))


def get_descriptor() -> AIHRModuleDescriptor:
    return AIHRModuleDescriptor(
        module_id="M6",
        title="18 分钟轻量实战笔试",
        short_summary="10 分钟代码修复透明单测 + 8 分钟结合简历短设计（取消 90s Diff 追问），温和基础防作弊。",
        depends_on_modules=["M0", "M1", "M3", "M5"],
        upstream_envelopes=["InvitationTokenEnvelope", "BlueprintSnapshot", "ForensicLedgerEnvelope"],
        produced_envelope="ExamAssessmentEnvelope",
        emitted_events=["exam.graded"],
        doc_path="docs/modules/M6-adversarial-exam/functional.md",
        demo_ids=["M6-DEMO-01", "M6-DEMO-02", "M6-DEMO-03"],
        order=8,
        mount=mount_m6,
    )
