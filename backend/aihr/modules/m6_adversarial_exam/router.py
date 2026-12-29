# TRACE: M6-FN-01..04 / M6-IMPL-01..04 -> docs/modules/M6-adversarial-exam/functional.md
"""M6 REST 路由（/api/m6）。"""

from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field, field_validator
from starlette.concurrency import run_in_threadpool
from typing import Any

from aihr.kernel.envelopes import ExamAssessmentEnvelope
from aihr.kernel.llm_gateway import LLMTransientError

from .cartridges import MAX_ZIP_BYTES, list_cartridges
from .demo_cases import M6_DEMO_CATALOG, run_m6_demo
from .service import ExamService


def _format_candidate_exam_result(
    env: ExamAssessmentEnvelope,
    next_interview_path: str | None,
) -> dict[str, Any]:
    # 硬红线：候选人端仅返回分数状态与下游入口，严禁泄露 design_notes、arch_feedback 等内部评语/面试提纲
    return {
        "exam_session_id": env.exam_session_id,
        "candidate_id": env.candidate_id,
        "job_slug": env.job_slug,
        "cartridge_id": env.cartridge_id,
        "duration_minutes": env.duration_minutes,
        "exam_status": env.exam_status,
        "part1_code_score": env.part1_code_score,
        "blackbox_score": env.blackbox_score,
        "arch_review_score": env.arch_review_score,
        "part2_design_score": env.part2_design_score,
        "exam_total_score": env.exam_total_score,
        "passed": env.passed,
        "basic_telemetry": env.basic_telemetry,
        "next_interview_path": next_interview_path,
    }


class SmokeRunRequest(BaseModel):
    code: str = Field(default="", max_length=200_000)
    project_files: dict[str, str] | None = None
    blur_count: int = Field(default=0, ge=0)
    max_paste_chars: int = Field(default=0, ge=0)


class SubmitExamRequest(BaseModel):
    code: str = Field(default="", max_length=200_000)
    project_files: dict[str, str] | None = None
    design_answers: dict[str, str] = Field(default_factory=dict)
    blur_count: int = Field(default=0, ge=0)
    max_paste_chars: int = Field(default=0, ge=0)

    @field_validator("design_answers")
    @classmethod
    def _validate_design_answers(cls, v: dict[str, str]) -> dict[str, str]:
        if len(v) > 10:
            raise ValueError("问答条目数量超出上限（最多 10 题）")
        cleaned: dict[str, str] = {}
        for k, ans in v.items():
            text = str(ans or "")
            if len(text) > 10_000:
                raise ValueError(f"题目 {k} 回答长度超过上限（最大 10000 字）")
            cleaned[str(k)] = text
        return cleaned


def build_m6_router(service: ExamService) -> APIRouter:
    router = APIRouter(prefix="/api/m6", tags=["M6-45分钟迷你Agent项目实战笔试"])

    @router.get("/cartridges")
    def get_cartridges():
        return {"cartridges": list_cartridges()}

    @router.post("/sessions/{token}/start")
    def start_session(token: str):
        return service.start_session(token)

    @router.get("/sessions/{token}/starter-kit.zip")
    def download_starter_kit(token: str):
        blob = service.get_starter_zip(token)
        return Response(
            content=blob,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="mini-agent-starter-kit.zip"'},
        )

    @router.post("/sessions/{token}/upload-zip")
    async def upload_project_zip(token: str, file: UploadFile = File(...)):
        raw = await file.read(MAX_ZIP_BYTES + 1)
        if len(raw) > MAX_ZIP_BYTES:
            raise HTTPException(status_code=400, detail=f"压缩包大小超过限制（最大 {MAX_ZIP_BYTES // 1024 // 1024} MB）")
        try:
            return await run_in_threadpool(service.upload_project_zip, token, raw)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/sessions/{token}/run-smoke")
    def run_smoke(token: str, req: SmokeRunRequest):
        try:
            return service.run_smoke(
                token,
                project_files=req.project_files,
                code=req.code,
                blur_count=req.blur_count,
                max_paste_chars=req.max_paste_chars,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/sessions/{token}/submit")
    def submit_exam(token: str, req: SubmitExamRequest):
        try:
            env = service.submit_exam(
                token,
                project_files=req.project_files,
                code=req.code,
                design_answers=req.design_answers,
                blur_count=req.blur_count,
                max_paste_chars=req.max_paste_chars,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except LLMTransientError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        next_itv: str | None = None
        try:
            portal = service.depot.get_candidate_portal_status(env.candidate_id)
            next_itv = portal.get("interview_path")
        except KeyError:
            next_itv = None
        return _format_candidate_exam_result(env, next_itv)

    @router.get("/sessions/{token}/result")
    def get_result(token: str):
        env = service.get_result(token)
        if env is None:
            raise HTTPException(status_code=404, detail="尚未交卷或会话不存在")
        next_itv: str | None = None
        try:
            portal = service.depot.get_candidate_portal_status(env.candidate_id)
            next_itv = portal.get("interview_path")
        except KeyError:
            next_itv = None
        return _format_candidate_exam_result(env, next_itv)

    @router.post("/sweep-expired")
    def sweep_expired():
        ids = service.sweep_expired()
        return {"expired_candidate_ids": ids, "count": len(ids)}

    @router.get("/admin/papers")
    def list_admin_papers():
        papers = service.list_admin_papers()
        return {"papers": papers, "count": len(papers)}

    @router.get("/admin/papers/{candidate_id}")
    def get_admin_paper(candidate_id: str):
        paper = service.get_admin_paper(candidate_id)
        if paper is None:
            raise HTTPException(status_code=404, detail=f"未找到候选人 {candidate_id} 的笔试试卷")
        return paper

    @router.get("/demos")
    def list_demos():
        return {"module_id": "M6", "demos": M6_DEMO_CATALOG}

    @router.post("/demos/{scenario_id}")
    def run_demo(scenario_id: str):
        try:
            return run_m6_demo(scenario_id, service).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
