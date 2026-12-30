# TRACE: M7-FN-01..04 / M7-IMPL-01..04 -> docs/modules/M7-redblue-interview/functional.md
"""M7 REST 路由（/api/m7）。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from aihr.kernel.envelopes import AntiCheatEvent
from aihr.kernel.llm_gateway import LLMTransientError

from .demo_cases import M7_DEMO_CATALOG, run_m7_demo
from .playbooks import list_playbooks
from .service import InterviewService


MAX_ANSWER_CHARS = 8000


class InterviewTurnRequest(BaseModel):
    answer: str = Field(..., max_length=8000)

    @field_validator("answer")
    @classmethod
    def _reject_blank_answer(cls, v: str) -> str:
        cleaned = (v or "").strip()
        if not cleaned:
            raise ValueError("回答内容不能为空或仅包含空白字符")
        if len(cleaned) > MAX_ANSWER_CHARS:
            raise ValueError(f"单轮回答长度不能超过 {MAX_ANSWER_CHARS} 字")
        return cleaned


def build_m7_router(service: InterviewService) -> APIRouter:
    router = APIRouter(prefix="/api/m7", tags=["M7-免摄像头七层AI追问面试"])

    @router.get("/playbooks")
    def get_playbooks():
        return {"playbooks": list_playbooks()}

    @router.post("/sessions/{token}/start")
    def start_session(token: str):
        try:
            return service.start_session(token)
        except LLMTransientError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @router.get("/sessions/{token}")
    def get_session(token: str):
        view = service.get_session(token)
        if view is None:
            raise HTTPException(status_code=404, detail="面试会话尚未开始")
        return view

    @router.post("/sessions/{token}/turn")
    def submit_turn(token: str, req: InterviewTurnRequest):
        try:
            return service.submit_turn(token, req.answer)
        except LLMTransientError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @router.post("/sessions/{token}/anti-cheat-event")
    def report_anti_cheat(token: str, event: AntiCheatEvent):
        return service.record_anti_cheat_event(token, event)

    @router.post("/sessions/{token}/finish")
    def finish_session(token: str):
        # 硬红线：禁止 0 轮提前交白卷，且候选人端仅返回脱敏公共视图（严禁泄露 person_portrait、分值与内部 flags）
        try:
            service.finish_session(token, require_min_turns=1)
        except LLMTransientError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        view = service.get_session(token)
        assert view is not None
        return view

    @router.get("/admin/transcripts")
    def list_admin_transcripts():
        transcripts = service.list_admin_transcripts()
        return {"transcripts": transcripts, "count": len(transcripts)}

    @router.get("/admin/transcripts/{candidate_id}")
    def get_admin_transcript(candidate_id: str):
        tr = service.get_admin_transcript(candidate_id)
        if tr is None:
            raise HTTPException(status_code=404, detail=f"未找到候选人 {candidate_id} 的面试记录")
        return tr

    @router.get("/demos")
    def list_demos():
        return {"module_id": "M7", "demos": M7_DEMO_CATALOG}

    @router.post("/demos/{scenario_id}")
    def run_demo(scenario_id: str):
        try:
            return run_m7_demo(scenario_id, service).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
