# TRACE: M3-FN-01..06 / M3-DES-01..06 -> docs/modules/M3-static-forensics/functional.md
"""M3 模块入口：挂载全量 LLM 深度审查与 Docker 盲盒测试，订阅 resume.parsed。"""

from __future__ import annotations

from fastapi import FastAPI

from aihr.config import AIHRSettings
from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import HandoffEventType
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.llm_gateway import OpenAICompatibleGateway
from aihr.kernel.registry import AIHRModuleDescriptor

from .router import build_m3_router
from .service import ForensicsService


def mount_m3(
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
    service = ForensicsService(
        kernel,
        depot,
        handoff_bus,
        gateway,
        repo_mirror_root=cfg.repo_mirror_root,
        enable_remote_git_clone=cfg.enable_remote_git_clone,
        auto_docker_build=cfg.auto_docker_build,
    )
    handoff_bus.subscribe(HandoffEventType.RESUME_PARSED, "M3", service.on_resume_parsed)
    app.state.m3_service = service
    app.include_router(build_m3_router(service))


def get_descriptor() -> AIHRModuleDescriptor:
    return AIHRModuleDescriptor(
        module_id="M3",
        title="简历深度查假与实测核验",
        short_summary="全量 LLM 必查五项+自由洞察、联动 M9 雷同标杆、个人 Toy 提权/开源 Diff、轻量 AgentOPS 与 Docker 盲盒实测。",
        depends_on_modules=["M0", "M1", "M2", "M9"],
        upstream_envelopes=["BlueprintSnapshot", "ParsedResumeEnvelope", "KnowledgeSyncEnvelope", "EvolutionRuleEnvelope"],
        produced_envelope="ForensicLedgerEnvelope",
        subscribed_events=["resume.parsed"],
        emitted_events=["forensics.completed"],
        doc_path="docs/modules/M3-static-forensics/functional.md",
        demo_ids=["M3-DEMO-01", "M3-DEMO-02", "M3-DEMO-03", "M3-DEMO-04"],
        order=5,
        mount=mount_m3,
    )
