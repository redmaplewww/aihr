# TRACE: M9-FN-01 / M9-FN-02 / M9-FN-03 / M9-FN-04 -> docs/modules/M9-knowledge-hub/functional.md
"""M9 REST 路由（/api/m9）。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .demo_cases import M9_DEMO_CATALOG, run_m9_demo
from .indexer import PIIViolationError
from .service import KnowledgeDocumentRequest, KnowledgeHubService, OssFingerprintRequest


class KnowledgeQueryRequest(BaseModel):
    query_text: str
    asset_types: list[str] | None = None
    job_slug: str | None = None
    top_k: int = 5


class PromoteBenchmarkRequest(BaseModel):
    note: str = Field(default="")


def build_m9_router(service: KnowledgeHubService) -> APIRouter:
    router = APIRouter(prefix="/api/m9", tags=["M9-招聘全景知识库"])

    @router.get("/documents")
    def list_documents(asset_type: str | None = None, job_slug: str | None = None):
        docs = service.store.list_documents(asset_type=asset_type, job_slug=job_slug)
        return {"documents": docs, "count": len(docs)}

    @router.post("/documents")
    def create_document(req: KnowledgeDocumentRequest):
        try:
            env = service.ingest_document(req)
        except PIIViolationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return env.model_dump(mode="json")

    @router.delete("/documents/{doc_id}")
    def delete_document(doc_id: str):
        ok = service.store.delete_document(doc_id)
        if not ok:
            raise HTTPException(status_code=404, detail=f"未找到知识文档：{doc_id}")
        return {"deleted": True, "doc_id": doc_id}

    @router.post("/query")
    def query_kb(req: KnowledgeQueryRequest):
        res = service.query_knowledge(
            req.query_text,
            asset_types=req.asset_types,
            job_slug=req.job_slug,
            top_k=req.top_k,
        )
        return res.model_dump(mode="json")

    @router.post("/benchmarks/promote/{candidate_id}")
    def promote_benchmark(candidate_id: str, req: PromoteBenchmarkRequest | None = None):
        try:
            env = service.promote_dossier_to_gold(candidate_id, note=(req.note if req else ""))
        except PIIViolationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return env.model_dump(mode="json")

    @router.get("/oss-fingerprints")
    def list_oss_fingerprints():
        fps = service.store.list_oss_fingerprints()
        return {"fingerprints": fps, "count": len(fps)}

    @router.post("/oss-fingerprints")
    def create_oss_fingerprint(req: OssFingerprintRequest):
        fp_id = req.fp_id or f"fp_{uuid.uuid4().hex[:8]}"
        saved = service.store.save_oss_fingerprint(
            fp_id=fp_id,
            upstream_repo_url=req.upstream_repo_url,
            repo_name=req.repo_name,
            signature_tokens=req.signature_tokens,
            key_paths=req.key_paths,
        )
        return saved

    @router.get("/clusters")
    def get_clusters():
        clusters = service.compute_clusters()
        return {"clusters": clusters, "count": len(clusters)}

    @router.get("/demos")
    def list_demos():
        return {"module_id": "M9", "demos": M9_DEMO_CATALOG}

    @router.post("/demos/{scenario_id}")
    def run_demo(scenario_id: str):
        try:
            return run_m9_demo(scenario_id, service).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
