# TRACE: M5-FN-01 / M5-FN-02 / M5-FN-03 -> docs/modules/M5-outbox-gate/functional.md
"""M5 REST 路由（/api/m5）。"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .demo_cases import M5_DEMO_CATALOG, run_m5_demo
from .service import OutboxGateService


class GrayDecisionRequest(BaseModel):
    decision: Literal["approve_exam", "reject"]
    reviewer: str = "hr_admin"
    note: str = ""


class ApproveSendRequest(BaseModel):
    reviewer: str = "hr_admin"


def build_m5_router(service: OutboxGateService) -> APIRouter:
    router = APIRouter(prefix="/api/m5", tags=["M5-人工复核与考试发信"])

    @router.get("/gray-queue")
    def list_gray_queue():
        items = service.store.list_gray_queue()
        return {"items": items, "count": len(items)}

    @router.post("/gray-queue/{candidate_id}/decide")
    def decide_gray(candidate_id: str, req: GrayDecisionRequest):
        env = service.decide_gray(candidate_id, req.decision, req.reviewer, req.note)
        return {
            "candidate_id": candidate_id,
            "decision": req.decision,
            "invitation": env.model_dump(mode="json") if env else None,
        }

    @router.get("/outbox")
    def list_outbox():
        items = [o.model_dump(mode="json") for o in service.store.list_outbox()]
        return {"outbox": items, "count": len(items)}

    @router.post("/outbox/{outbox_id}/approve")
    def approve_outbox(outbox_id: str, req: ApproveSendRequest | None = None):
        try:
            env = service.approve_and_send(outbox_id, reviewer=(req.reviewer if req else "hr_admin"))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return env.model_dump(mode="json")

    @router.get("/demos")
    def list_demos():
        return {"module_id": "M5", "demos": M5_DEMO_CATALOG}

    @router.post("/demos/{scenario_id}")
    def run_demo(scenario_id: str):
        try:
            return run_m5_demo(scenario_id, service).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
