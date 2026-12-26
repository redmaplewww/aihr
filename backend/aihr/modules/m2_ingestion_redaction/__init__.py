# TRACE: M2-FN-01 / M2-FN-02 / M2-FN-03 / M2-FN-04 -> docs/modules/M2-ingestion-redaction/functional.md
"""M2 模块入口：挂载简历解析、防作弊扫描与双态脱敏服务。"""

from __future__ import annotations

from fastapi import FastAPI

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.registry import AIHRModuleDescriptor

from .router import build_m2_router
from .service import IngestionService


def mount_m2(
    app: FastAPI,
    kernel: SQLiteKernel,
    depot: EnvelopeDepot,
    handoff_bus: HandoffBus,
) -> None:
    service = IngestionService(kernel, depot, handoff_bus)
    app.state.m2_service = service
    app.include_router(build_m2_router(service))


def get_descriptor() -> AIHRModuleDescriptor:
    return AIHRModuleDescriptor(
        module_id="M2",
        title="简历收集与隐私脱敏",
        short_summary="核对岗位后接收投递与 ZIP 批量简历，拦截损坏乱码件与白字作弊，拆出隐私与盲评正文。",
        depends_on_modules=["M0", "M1"],
        upstream_envelopes=["BlueprintSnapshot"],
        produced_envelope="ParsedResumeEnvelope",
        emitted_events=["resume.parsed"],
        doc_path="docs/modules/M2-ingestion-redaction/functional.md",
        demo_ids=["M2-DEMO-01", "M2-DEMO-02", "M2-DEMO-03", "M2-DEMO-04"],
        order=3,
        mount=mount_m2,
    )
