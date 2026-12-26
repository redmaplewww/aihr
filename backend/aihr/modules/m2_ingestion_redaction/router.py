# TRACE: M2-FN-01 / M2-FN-02 / M2-FN-03 / M2-FN-04 / M2-IMPL-01 / M2-IMPL-04 -> docs/modules/M2-ingestion-redaction/functional.md
"""M2 REST 路由（/api/m2）。"""

from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from .adapters import UnsafeArchiveError
from .demo_cases import M2_DEMO_CATALOG, run_m2_demo
from .service import IngestionService


def build_m2_router(service: IngestionService) -> APIRouter:
    router = APIRouter(prefix="/api/m2", tags=["M2-简历收集与隐私脱敏"])

    @router.get("/public/jobs/{job_slug}")
    def get_public_job(job_slug: str):
        bp = service.depot.require_blueprint(job_slug)
        return {
            "slug": bp.slug,
            "title": bp.title,
            "department": bp.department,
            "summary": bp.summary,
            "exam_duration_minutes": bp.exam_duration_minutes,
            "hard_requirements": bp.hard_requirements,
            "version": bp.version,
        }

    @router.post("/public/jobs/{job_slug}/apply")
    async def apply_public_job(
        job_slug: str,
        file: UploadFile = File(...),
        name: str = Form(""),
        email: str = Form(""),
    ):
        raw = await file.read()
        try:
            res = service.ingest_upload(
                job_slug,
                file.filename or "resume.txt",
                raw,
                channel="public_apply",
                submitted_email=email or None,
                submitted_name=name or None,
            )
        except UnsafeArchiveError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        item = res["items"][0] if res["items"] else {}
        return {
            "candidate_id": item.get("candidate_id"),
            "parse_status": item.get("parse_status"),
            "deduplicated": item.get("deduplicated", False),
            "message": "投递已接收并完成隐私脱敏" if item.get("parse_status") == "OK" else "文件异常，已进入待重试队列",
        }

    @router.post("/import")
    async def import_resumes(
        job_slug: str = Form("ai-agent-engineer"),
        file: UploadFile = File(...),
        submitted_email: str = Form(""),
        submitted_name: str = Form(""),
    ):
        raw = await file.read()
        try:
            return service.ingest_upload(
                job_slug,
                file.filename or "resume.zip",
                raw,
                channel="manual_import",
                submitted_email=submitted_email or None,
                submitted_name=submitted_name or None,
            )
        except UnsafeArchiveError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/envelopes")
    def list_envelopes(job_slug: str | None = None):
        items = [e.model_dump(mode="json") for e in service.store.list_all(job_slug)]
        return {"envelopes": items, "count": len(items)}

    @router.get("/envelopes/{candidate_id}")
    def get_envelope(candidate_id: str):
        env = service.store.get(candidate_id)
        if env is None:
            raise HTTPException(status_code=404, detail=f"未找到简历信封：{candidate_id}")
        return env.model_dump(mode="json")

    @router.get("/demos")
    def list_demos():
        return {"module_id": "M2", "demos": M2_DEMO_CATALOG}

    @router.post("/demos/{scenario_id}")
    def run_demo(scenario_id: str):
        try:
            return run_m2_demo(scenario_id, service).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
