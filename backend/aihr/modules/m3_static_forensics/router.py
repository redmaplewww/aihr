# TRACE: M3-FN-01..06 / M3-IMPL-01..06 -> docs/modules/M3-static-forensics/functional.md
"""M3 REST 路由（/api/m3）。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .demo_cases import M3_DEMO_CATALOG, run_m3_demo
from .service import ForensicsService


def build_m3_router(service: ForensicsService) -> APIRouter:
    router = APIRouter(prefix="/api/m3", tags=["M3-简历深度查假与实测核验"])

    @router.post("/inspect/{candidate_id}")
    def inspect_candidate(candidate_id: str):
        ledger = service.inspect_candidate(candidate_id)
        return ledger.model_dump(mode="json")

    @router.get("/ledgers")
    def list_ledgers(job_slug: str | None = None):
        items = [l.model_dump(mode="json") for l in service.store.list_ledgers(job_slug)]
        return {"ledgers": items, "count": len(items)}

    @router.get("/ledgers/{candidate_id}")
    def get_ledger(candidate_id: str):
        ledger = service.store.get_ledger(candidate_id)
        if ledger is None:
            raise HTTPException(status_code=404, detail=f"未找到查假账本：{candidate_id}")
        return ledger.model_dump(mode="json")

    @router.get("/repo-audits/{candidate_id}")
    def list_repo_audits(candidate_id: str):
        audits = service.store.list_repo_audits(candidate_id)
        return {"audits": audits, "count": len(audits)}

    @router.get("/docker-runs/{run_id}")
    def get_docker_run(run_id: str):
        run = service.store.get_docker_run(run_id)
        if run is None:
            raise HTTPException(status_code=404, detail=f"未找到容器实测记录：{run_id}")
        return run

    @router.get("/demos")
    def list_demos():
        return {"module_id": "M3", "demos": M3_DEMO_CATALOG}

    @router.post("/demos/{scenario_id}")
    def run_demo(scenario_id: str):
        try:
            return run_m3_demo(scenario_id, service).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
