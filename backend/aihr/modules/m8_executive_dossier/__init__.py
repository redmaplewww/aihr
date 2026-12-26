# TRACE: M8-FN-01..03 / M8-DES-01..03 -> docs/modules/M8-executive-dossier/functional.md
"""M8 模块入口：纯只读汇总 M1..M7 信封，订阅 exam.graded 与 interview.completed。"""

from __future__ import annotations

from fastapi import FastAPI

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import HandoffEventType
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.registry import AIHRModuleDescriptor

from .router import build_m8_router
from .service import DossierService


def mount_m8(
    app: FastAPI,
    kernel: SQLiteKernel,
    depot: EnvelopeDepot,
    handoff_bus: HandoffBus,
) -> None:
    service = DossierService(kernel, depot, handoff_bus)
    handoff_bus.subscribe(HandoffEventType.EXAM_GRADED, "M8", service.on_stage_progressed)
    handoff_bus.subscribe(HandoffEventType.INTERVIEW_COMPLETED, "M8", service.on_stage_progressed)
    app.state.m8_service = service
    app.include_router(build_m8_router(service))


def get_descriptor() -> AIHRModuleDescriptor:
    return AIHRModuleDescriptor(
        module_id="M8",
        title="终审报告与招聘漏斗",
        short_summary="只读汇总全流程记录（含盲盒产品体验分、开源 Diff、防作弊分级），生成终审对比报告与漏斗。",
        depends_on_modules=["M0", "M1", "M2", "M3", "M4", "M5", "M6", "M7"],
        upstream_envelopes=[
            "BlueprintSnapshot",
            "ParsedResumeEnvelope",
            "ForensicLedgerEnvelope",
            "ScoringRouteEnvelope",
            "InvitationTokenEnvelope",
            "ExamAssessmentEnvelope",
            "InterviewAssessmentEnvelope",
        ],
        produced_envelope="ExecutiveDossierEnvelope",
        subscribed_events=["exam.graded", "interview.completed"],
        emitted_events=["dossier.synthesized"],
        doc_path="docs/modules/M8-executive-dossier/functional.md",
        demo_ids=["M8-DEMO-01", "M8-DEMO-02", "M8-DEMO-03"],
        order=10,
        mount=mount_m8,
    )
