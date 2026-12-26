# TRACE: M1-FN-01 / M1-FN-02 / M1-FN-03 / M1-IMPL-01 / M1-IMPL-02 / M1-IMPL-03 -> docs/modules/M1-blueprint-gates/functional.md
"""M1 REST 路由（/api/m1）。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from aihr.kernel.envelopes import HardGateCheckInput

from .demo_cases import M1_DEMO_CATALOG, run_m1_demo
from .hard_gates import HardGateRegistry
from .store import BlueprintStore, BlueprintUpsertRequest, BlueprintValidationError


class HardGateDryRunRequest(BaseModel):
    job_slug: str = "ai-agent-engineer"
    gate_input: HardGateCheckInput = Field(...)


def build_m1_router(store: BlueprintStore, registry: HardGateRegistry) -> APIRouter:
    router = APIRouter(prefix="/api/m1", tags=["M1-岗位要求与淘汰红线"])

    @router.get("/blueprints")
    def list_blueprints():
        items = [bp.model_dump(mode="json") for bp in store.list_snapshots()]
        return {"blueprints": items, "count": len(items)}

    @router.get("/blueprints/{slug}")
    def get_blueprint(slug: str):
        bp = store.get_snapshot(slug)
        if bp is None:
            raise HTTPException(status_code=404, detail=f"未找到岗位标准：{slug}")
        return bp.model_dump(mode="json")

    @router.put("/blueprints/{slug}")
    def upsert_blueprint(slug: str, req: BlueprintUpsertRequest):
        try:
            bp = store.upsert_blueprint(req, slug_override=slug)
        except BlueprintValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return bp.model_dump(mode="json")

    @router.get("/hard-gates")
    def list_hard_gates():
        return {"rules": registry.list_metadata()}

    @router.post("/hard-gates/dry-run")
    def dry_run_hard_gates(req: HardGateDryRunRequest):
        bp = store.get_snapshot(req.job_slug) or store.ensure_builtins()
        hits = store.depot.evaluate_hard_gates(bp, req.gate_input)
        return {
            "job_slug": bp.slug,
            "hard_rejected": bool(hits),
            "hits": [h.model_dump(mode="json") for h in hits],
        }

    @router.get("/demos")
    def list_demos():
        return {"module_id": "M1", "demos": M1_DEMO_CATALOG}

    @router.post("/demos/{scenario_id}")
    def run_demo(scenario_id: str):
        try:
            return run_m1_demo(scenario_id, store, registry).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
