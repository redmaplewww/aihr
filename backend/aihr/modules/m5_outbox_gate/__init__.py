# TRACE: M5-FN-01 / M5-FN-02 / M5-FN-03 -> docs/modules/M5-outbox-gate/functional.md
"""M5 模块入口：双向订阅 scoring.routed 与 exam.graded。"""

from __future__ import annotations

from fastapi import FastAPI

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import HandoffEventType
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.registry import AIHRModuleDescriptor

from .router import build_m5_router
from .service import OutboxGateService


def mount_m5(
    app: FastAPI,
    kernel: SQLiteKernel,
    depot: EnvelopeDepot,
    handoff_bus: HandoffBus,
) -> None:
    service = OutboxGateService(kernel, depot, handoff_bus)
    handoff_bus.subscribe(HandoffEventType.SCORING_ROUTED, "M5", service.on_scoring_routed)
    handoff_bus.subscribe(HandoffEventType.EXAM_GRADED, "M5", service.on_exam_graded)
    app.state.m5_service = service
    app.include_router(build_m5_router(service))


def get_descriptor() -> AIHRModuleDescriptor:
    return AIHRModuleDescriptor(
        module_id="M5",
        title="人工复核与考试发信",
        short_summary="承接初筛待复核/过线与笔试及格回流名单，HR 拍板并审核发送考试通知激活专属链接。",
        depends_on_modules=["M0", "M1", "M2", "M4"],
        upstream_envelopes=["BlueprintSnapshot", "ParsedResumeEnvelope", "ScoringRouteEnvelope", "ExamAssessmentEnvelope"],
        produced_envelope="InvitationTokenEnvelope",
        subscribed_events=["scoring.routed", "exam.graded"],
        emitted_events=["invitation.updated"],
        doc_path="docs/modules/M5-outbox-gate/functional.md",
        demo_ids=["M5-DEMO-01", "M5-DEMO-02", "M5-DEMO-03"],
        order=7,
        mount=mount_m5,
    )
