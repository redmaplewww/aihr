# TRACE: M10-FN-01..04 / M10-IMPL-01..04 -> docs/modules/M10-evolution-observer/functional.md
"""M10 REST 路由（/api/m10）。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from aihr.kernel.llm_gateway import LLMTransientError

from .demo_cases import M10_DEMO_CATALOG, run_m10_demo
from .service import EvolutionObserverService


class SynthesizeRequest(BaseModel):
    job_slug: str | None = "ai-agent-engineer"
    min_samples: int = 3


class ApproveRuleRequest(BaseModel):
    approved_by: str = "admin"


class RollbackRuleRequest(BaseModel):
    target_version: int = 0


def build_m10_router(service: EvolutionObserverService) -> APIRouter:
    router = APIRouter(prefix="/api/m10", tags=["M10-筛查经验观察与自进化引擎"])

    @router.get("/observations")
    def list_observations(job_slug: str | None = None):
        items = service.store.list_observations(job_slug=job_slug)
        return {"observations": items, "count": len(items)}

    @router.post("/synthesize")
    def synthesize(req: SynthesizeRequest | None = None):
        body = req or SynthesizeRequest()
        try:
            props = service.synthesize_proposals(body.job_slug, min_samples=body.min_samples)
        except LLMTransientError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {"proposals": props, "count": len(props)}

    @router.get("/proposals")
    def list_proposals(job_slug: str | None = None):
        items = service.store.list_proposals(job_slug=job_slug)
        return {"proposals": items, "count": len(items)}

    @router.post("/proposals/{proposal_id}/backtest")
    def backtest_proposal(proposal_id: str):
        try:
            return service.backtest_proposal(proposal_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/proposals/{proposal_id}/approve")
    def approve_proposal(proposal_id: str, req: ApproveRuleRequest | None = None):
        try:
            env = service.approve_proposal(proposal_id, approved_by=(req.approved_by if req else "admin"))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return env.model_dump(mode="json")

    @router.post("/proposals/{proposal_id}/reject")
    def reject_proposal(proposal_id: str):
        try:
            return service.reject_proposal(proposal_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/rules")
    def list_rules(include_history: bool = False):
        if include_history:
            items = [r.model_dump(mode="json") for r in service.store.list_rule_versions()]
        else:
            items = [r.model_dump(mode="json") for r in service.get_active_rules()]
        return {"rules": items, "count": len(items)}

    @router.post("/rules/{rule_id}/rollback")
    def rollback_rule(rule_id: str, req: RollbackRuleRequest | None = None):
        try:
            env = service.rollback_rule(rule_id, target_version=(req.target_version if req else 0))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return env.model_dump(mode="json")

    @router.post("/rules/{rule_id}/disable")
    def disable_rule(rule_id: str):
        try:
            env = service.disable_rule(rule_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return env.model_dump(mode="json")

    @router.get("/demos")
    def list_demos():
        return {"module_id": "M10", "demos": M10_DEMO_CATALOG}

    @router.post("/demos/{scenario_id}")
    def run_demo(scenario_id: str):
        try:
            return run_m10_demo(scenario_id, service).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
