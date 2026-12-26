# TRACE: M4-FN-01..04 / M4-IMPL-01..04 -> docs/modules/M4-scoring-router/functional.md
"""M4 REST 路由（/api/m4）。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .demo_cases import M4_DEMO_CATALOG, run_m4_demo
from .service import ScoringRouterService


def build_m4_router(service: ScoringRouterService) -> APIRouter:
    router = APIRouter(prefix="/api/m4", tags=["M4-六维均衡打分与初筛分流"])

    @router.post("/evaluate/{candidate_id}")
    def evaluate_candidate(candidate_id: str):
        env = service.evaluate_candidate(candidate_id)
        return env.model_dump(mode="json")

    @router.get("/routes")
    def list_routes(job_slug: str | None = None):
        items = [r.model_dump(mode="json") for r in service.store.list_all(job_slug)]
        return {"routes": items, "count": len(items)}

    @router.get("/routes/{candidate_id}")
    def get_route(candidate_id: str):
        r = service.store.get(candidate_id)
        if r is None:
            raise HTTPException(status_code=404, detail=f"未找到初筛评分记录：{candidate_id}")
        return r.model_dump(mode="json")

    @router.get("/demos")
    def list_demos():
        return {"module_id": "M4", "demos": M4_DEMO_CATALOG}

    @router.post("/demos/{scenario_id}")
    def run_demo(scenario_id: str):
        try:
            return run_m4_demo(scenario_id, service).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
