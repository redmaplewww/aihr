# TRACE: M0-FN-01 / M0-FN-02 / M0-FN-03 / M0-FN-04 / M0-FN-05 -> docs/modules/M0-kernel-studio/functional.md
"""M0 REST API 路由（前缀 /api/m0）。"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from aihr.config import AIHRSettings
from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.registry import ModuleRegistry

from .demo_cases import DEMO_CATALOG, run_m0_demo
from .seed_data import seed_realistic_demo_dataset


class PreconditionProbeRequest(BaseModel):
    kind: Literal["missing_blueprint", "quarantined_resume", "pending_invitation"]
    subject_id: str = "probe_missing"


def build_m0_router(
    settings: AIHRSettings,
    kernel: SQLiteKernel,
    depot: EnvelopeDepot,
    handoff_bus: HandoffBus,
    registry: ModuleRegistry,
) -> APIRouter:
    router = APIRouter(prefix="/api/m0", tags=["M0 系统底座与总控台"])

    @router.get("/health")
    def get_health() -> dict[str, Any]:
        # TRACE: M0-FN-02
        return {
            "status": "ok",
            "baseline_version": "v2.0",
            "db": kernel.health_info(),
            "ports": depot.port_status(),
            "llm_configured": settings.llm_configured,
            "llm_model": settings.llm_model if settings.llm_configured else "未配置（涉及大模型调用将诚实暂停待重试）",
            "recent_events_count": len(handoff_bus.list_events(limit=100)),
        }

    @router.get("/topology")
    def get_topology() -> dict[str, Any]:
        # TRACE: M0-FN-05
        return registry.topology_snapshot(depot)

    @router.get("/handoffs/{subject_id}")
    def get_handoffs(subject_id: str) -> dict[str, Any]:
        # TRACE: M0-FN-04
        return {
            "subject_id": subject_id,
            "envelopes": depot.list_envelopes_for_subject(subject_id),
            "events": [e.model_dump(mode="json") for e in handoff_bus.list_events(subject_id=subject_id, limit=100)],
        }

    @router.get("/events")
    def list_events(limit: int = 50) -> dict[str, Any]:
        # TRACE: M0-FN-04
        safe_limit = max(1, min(int(limit), 200))
        return {"events": [e.model_dump(mode="json") for e in handoff_bus.list_events(limit=safe_limit)]}

    @router.get("/demos")
    def list_demos() -> dict[str, Any]:
        # TRACE: M0-FN-05
        return {"module_id": "M0", "demos": DEMO_CATALOG}

    @router.post("/demo/{scenario_id}")
    def run_demo(scenario_id: str) -> dict[str, Any]:
        # TRACE: M0-FN-01 / M0-FN-03 / M0-FN-04 / M0-FN-05
        try:
            result = run_m0_demo(scenario_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return result.model_dump(mode="json")

    @router.post("/test-precondition-409")
    def probe_precondition(body: PreconditionProbeRequest) -> dict[str, Any]:
        # TRACE: M0-FN-04
        if body.kind == "missing_blueprint":
            depot.require_blueprint(body.subject_id)
        elif body.kind == "quarantined_resume":
            depot.require_parsed_resume(body.subject_id, require_ok=True)
        else:
            depot.require_active_invitation(body.subject_id, "EXAM")
        return {"ok": True}

    @router.post("/seed-sample-data")
    def seed_sample_data(request: Request, force: bool = False) -> dict[str, Any]:
        # TRACE: M0-FN-05 -> 幂等写入覆盖全流程 11 模块的仿真测试数据
        return seed_realistic_demo_dataset(request.app, force=force)

    return router
