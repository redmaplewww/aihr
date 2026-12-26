# TRACE: M10-FN-01..04 / M10-DES-01..04 -> docs/modules/M10-evolution-observer/functional.md
"""M10 模块入口：注册 EvolutionRulePort 并订阅全链路观察事件。"""

from __future__ import annotations

from fastapi import FastAPI

from aihr.config import AIHRSettings
from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import HandoffEventType
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.llm_gateway import OpenAICompatibleGateway
from aihr.kernel.registry import AIHRModuleDescriptor

from .router import build_m10_router
from .service import EvolutionObserverService


def mount_m10(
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
    service = EvolutionObserverService(kernel, depot, handoff_bus, gateway)
    # 注册 EvolutionRulePort 供 M3 动态热注入已批准演进规则
    depot.register_evolution_rule_port(service.get_active_rules)
    handoff_bus.subscribe(HandoffEventType.FORENSICS_COMPLETED, "M10", service.on_forensics_completed)
    handoff_bus.subscribe(HandoffEventType.SCORING_ROUTED, "M10", service.on_stage_divergence)
    handoff_bus.subscribe(HandoffEventType.EXAM_GRADED, "M10", service.on_stage_divergence)
    handoff_bus.subscribe(HandoffEventType.INTERVIEW_COMPLETED, "M10", service.on_stage_divergence)
    handoff_bus.subscribe(HandoffEventType.DOSSIER_SYNTHESIZED, "M10", service.on_stage_divergence)
    handoff_bus.subscribe(HandoffEventType.INVITATION_UPDATED, "M10", service.on_invitation_updated)
    app.state.m10_service = service
    app.include_router(build_m10_router(service))


def get_descriptor() -> AIHRModuleDescriptor:
    return AIHRModuleDescriptor(
        module_id="M10",
        title="筛查经验观察与自进化引擎",
        short_summary="收集 M3 新线索与跨关偏差，AI 归纳规则并在 M9 标杆库影子回测，人工批准热注入与回滚。",
        depends_on_modules=["M0", "M3", "M4", "M5", "M6", "M7", "M8", "M9"],
        upstream_envelopes=[
            "ForensicLedgerEnvelope",
            "ScoringRouteEnvelope",
            "ExamAssessmentEnvelope",
            "InterviewAssessmentEnvelope",
            "ExecutiveDossierEnvelope",
        ],
        produced_envelope="EvolutionRuleEnvelope",
        subscribed_events=[
            "forensics.completed",
            "scoring.routed",
            "exam.graded",
            "interview.completed",
            "dossier.synthesized",
            "invitation.updated",
        ],
        emitted_events=["evolution.rule_published"],
        doc_path="docs/modules/M10-evolution-observer/functional.md",
        demo_ids=["M10-DEMO-01", "M10-DEMO-02", "M10-DEMO-03"],
        order=11,
        mount=mount_m10,
    )
