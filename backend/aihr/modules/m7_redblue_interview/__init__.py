# TRACE: M7-FN-01..04 / M7-DES-01..04 -> docs/modules/M7-redblue-interview/functional.md
"""M7 模块入口：挂载免摄像头七层四维追问面试与防作弊护栏。"""

from __future__ import annotations

from fastapi import FastAPI

from aihr.config import AIHRSettings
from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.llm_gateway import OpenAICompatibleGateway
from aihr.kernel.registry import AIHRModuleDescriptor

from .router import build_m7_router
from .service import InterviewService


def mount_m7(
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
    service = InterviewService(kernel, depot, handoff_bus, gateway)
    app.state.m7_service = service
    app.include_router(build_m7_router(service))


def get_descriptor() -> AIHRModuleDescriptor:
    return AIHRModuleDescriptor(
        module_id="M7",
        title="免摄像头七层 AI 追问面试",
        short_summary="D1..D7 七层四维立体深挖、四源证据对质与禁复制水印/输入法检测/全屏防切屏护栏。",
        depends_on_modules=["M0", "M1", "M3", "M5", "M6", "M9"],
        upstream_envelopes=["InvitationTokenEnvelope", "BlueprintSnapshot", "ForensicLedgerEnvelope", "ExamAssessmentEnvelope"],
        produced_envelope="InterviewAssessmentEnvelope",
        emitted_events=["interview.completed"],
        doc_path="docs/modules/M7-redblue-interview/functional.md",
        demo_ids=["M7-DEMO-01", "M7-DEMO-02", "M7-DEMO-03"],
        order=9,
        mount=mount_m7,
    )
