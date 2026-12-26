# TRACE: M9-FN-01 / M9-FN-02 / M9-FN-03 / M9-FN-04 -> docs/modules/M9-knowledge-hub/functional.md
"""M9 模块入口：注册 KnowledgeBasePort 并订阅 M2/M8/M10 交接事件。"""

from __future__ import annotations

from fastapi import FastAPI

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import HandoffEventType
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.registry import AIHRModuleDescriptor

from .router import build_m9_router
from .service import KnowledgeHubService


def mount_m9(
    app: FastAPI,
    kernel: SQLiteKernel,
    depot: EnvelopeDepot,
    handoff_bus: HandoffBus,
) -> None:
    service = KnowledgeHubService(kernel, depot, handoff_bus)
    service.ensure_seeds()
    # 向 M0 注册只读 KnowledgeBasePort 供 M3/M7/M10 调用
    depot.register_knowledge_port(service.query_knowledge)
    handoff_bus.subscribe(HandoffEventType.RESUME_PARSED, "M9", service.on_resume_parsed)
    handoff_bus.subscribe(HandoffEventType.DOSSIER_SYNTHESIZED, "M9", service.on_dossier_synthesized)
    handoff_bus.subscribe(HandoffEventType.EVOLUTION_RULE_PUBLISHED, "M9", service.on_rule_published)
    app.state.m9_service = service
    app.include_router(build_m9_router(service))


def get_descriptor() -> AIHRModuleDescriptor:
    return AIHRModuleDescriptor(
        module_id="M9",
        title="招聘全景知识库",
        short_summary="统一沉淀脱敏简历、项目切片、优质标杆简历、技术栈、开源指纹与自由情报，提供混合召回。",
        depends_on_modules=["M0", "M2"],
        upstream_envelopes=["ParsedResumeEnvelope", "ExecutiveDossierEnvelope"],
        produced_envelope="KnowledgeSyncEnvelope",
        subscribed_events=["resume.parsed", "dossier.synthesized", "evolution.rule_published"],
        emitted_events=["knowledge.indexed"],
        doc_path="docs/modules/M9-knowledge-hub/functional.md",
        demo_ids=["M9-DEMO-01", "M9-DEMO-02", "M9-DEMO-03"],
        order=4,
        mount=mount_m9,
    )
