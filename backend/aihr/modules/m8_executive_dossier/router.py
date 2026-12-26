# TRACE: M8-FN-01..03 / M8-IMPL-01..03 -> docs/modules/M8-executive-dossier/functional.md
"""M8 REST 路由（/api/m8）。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .demo_cases import M8_DEMO_CATALOG, run_m8_demo
from .service import DossierService


def build_m8_router(service: DossierService) -> APIRouter:
    router = APIRouter(prefix="/api/m8", tags=["M8-终审报告与招聘漏斗"])

    @router.post("/synthesize/{candidate_id}")
    def synthesize_candidate(candidate_id: str):
        env = service.synthesize_for_candidate(candidate_id)
        return env.model_dump(mode="json")

    @router.get("/dossiers")
    def list_dossiers(job_slug: str | None = None):
        items = [d.model_dump(mode="json") for d in service.store.list_all(job_slug)]
        return {"dossiers": items, "count": len(items)}

    @router.get("/dossiers/{candidate_id}")
    def get_dossier(candidate_id: str):
        d = service.store.get(candidate_id)
        if d is None:
            raise HTTPException(status_code=404, detail=f"未找到终审报告：{candidate_id}")
        return d.model_dump(mode="json")

    @router.get("/funnel-overview")
    def funnel_overview(job_slug: str | None = None):
        return service.funnel_overview(job_slug)

    @router.get("/meta-competencies")
    def list_meta_competencies(job_slug: str | None = None):
        items = service.list_meta_competencies(job_slug)
        return {"items": items, "count": len(items)}

    @router.get("/meta-competencies/{candidate_id}")
    def get_meta_competencies(candidate_id: str):
        return service.get_meta_competencies(candidate_id)

    @router.get("/demos")
    def list_demos():
        return {"module_id": "M8", "demos": M8_DEMO_CATALOG}

    @router.post("/demos/{scenario_id}")
    def run_demo(scenario_id: str):
        try:
            return run_m8_demo(scenario_id, service).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
