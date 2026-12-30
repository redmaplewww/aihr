# TRACE: M2-FN-01 / M2-FN-02 / M2-FN-03 / M2-FN-04 / M2-IMPL-01 / M2-IMPL-04 -> docs/modules/M2-ingestion-redaction/functional.md
"""M2 REST 路由（/api/m2）。"""

from __future__ import annotations

import hmac
from pathlib import PurePosixPath

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from aihr.kernel.envelopes import HandoffEventType
from aihr.kernel.security import sign_purpose_token, verify_purpose_token

from .adapters import UnsafeArchiveError
from .demo_cases import M2_DEMO_CATALOG, run_m2_demo
from .service import IngestionService

MAX_PUBLIC_RESUME_BYTES = 15 * 1024 * 1024
MAX_IMPORT_BYTES = 50 * 1024 * 1024
_PUBLIC_ALLOWED_EXTS = {".pdf", ".docx", ".md", ".txt", ".html", ".htm"}


class PortalLookupRequest(BaseModel):
    candidate_id: str
    email: str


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
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        name: str = Form(""),
        email: str = Form(""),
    ):
        filename = (file.filename or "resume.txt").strip()
        ext = PurePosixPath(filename).suffix.lower()
        if ext == ".zip":
            raise HTTPException(
                status_code=400,
                detail="公开投递仅支持单份简历文件（PDF/DOCX/MD/TXT/HTML），不支持上传压缩包",
            )
        if ext not in _PUBLIC_ALLOWED_EXTS:
            raise HTTPException(
                status_code=400,
                detail="不支持的文件格式，请上传 PDF / DOCX / MD / TXT / HTML 格式简历",
            )
        raw = await file.read(MAX_PUBLIC_RESUME_BYTES + 1)
        if len(raw) > MAX_PUBLIC_RESUME_BYTES:
            raise HTTPException(status_code=413, detail="简历文件超过 15MB 大小限制")
        if not raw:
            raise HTTPException(status_code=400, detail="上传的简历文件为空")
        env, is_dup, _ = service.ingest_single(
            job_slug,
            filename,
            raw,
            channel="public_apply",
            submitted_email=email.strip() or None,
            submitted_name=name.strip() or None,
            emit_event=False,
        )
        cid = env.candidate_id
        parse_status = env.parse_status
        if not is_dup and parse_status == "OK" and cid:
            background_tasks.add_task(
                service.handoff_bus.emit,
                HandoffEventType.RESUME_PARSED,
                "M2",
                cid,
                f"公开投递简历「{filename}」脱敏通过，后台移交 M3 与 M9",
            )
        portal_token: str | None = None
        portal: dict | None = None
        if cid:
            allow_portal = not is_dup
            if is_dup and email.strip():
                parsed_existing = service.store.get(cid)
                stored_email = (parsed_existing.identity_vault.raw_email if parsed_existing else "").strip().lower()
                if stored_email and hmac.compare_digest(email.strip().lower(), stored_email):
                    allow_portal = True
            if allow_portal:
                portal_token = sign_purpose_token(
                    {"candidate_id": cid, "job_slug": job_slug},
                    "PORTAL",
                    service.depot.token_secret,
                )
                try:
                    portal = service.depot.get_candidate_portal_status(cid)
                except KeyError:
                    portal = None
        return {
            "candidate_id": cid or None,
            "parse_status": parse_status,
            "deduplicated": is_dup,
            "message": "投递已接收并完成隐私脱敏" if parse_status == "OK" else "文件异常，已进入待重试队列",
            "portal_token": portal_token,
            "portal": portal,
        }

    @router.get("/public/portal/{portal_token}")
    def get_public_portal(portal_token: str):
        claims = verify_purpose_token(portal_token, "PORTAL", service.depot.token_secret)
        cid = str(claims.get("candidate_id") or "")
        try:
            return service.depot.get_candidate_portal_status(cid)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="未找到对应的投递记录") from exc

    @router.post("/public/jobs/{job_slug}/lookup")
    def lookup_public_portal(job_slug: str, req: PortalLookupRequest):
        cid = req.candidate_id.strip()
        email_in = req.email.strip().lower()
        parsed = service.store.get(cid) if cid else None
        stored_email = (parsed.identity_vault.raw_email if parsed else "").strip().lower()
        if (
            parsed is None
            or parsed.job_slug != job_slug
            or not email_in
            or not stored_email
            or not hmac.compare_digest(email_in, stored_email)
        ):
            raise HTTPException(status_code=404, detail="未找到匹配的投递记录，请核对投递编号与投递邮箱")
        tok = sign_purpose_token(
            {"candidate_id": parsed.candidate_id, "job_slug": parsed.job_slug},
            "PORTAL",
            service.depot.token_secret,
        )
        return {
            "portal_token": tok,
            "portal": service.depot.get_candidate_portal_status(parsed.candidate_id),
        }

    @router.post("/import")
    async def import_resumes(
        job_slug: str = Form("ai-agent-engineer"),
        file: UploadFile = File(...),
        submitted_email: str = Form(""),
        submitted_name: str = Form(""),
    ):
        raw = await file.read(MAX_IMPORT_BYTES + 1)
        if len(raw) > MAX_IMPORT_BYTES:
            raise HTTPException(status_code=413, detail="上传文件超过 50MB 大小限制")
        try:
            return await run_in_threadpool(
                service.ingest_upload,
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
