# TRACE: M9-FN-01 / M9-FN-02 / M9-FN-03 / M9-FN-04 / M9-IMPL-03 -> docs/modules/M9-knowledge-hub/functional.md
"""M9 招聘全景知识库服务：注册 KnowledgeBasePort、订阅 M2/M8/M10 事件、零 PII 入库与标杆晋升。"""

from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, Field

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import (
    ExecutiveDossierEnvelope,
    HandoffEventType,
    KnowledgeAssetType,
    KnowledgeQueryResult,
    KnowledgeSyncEnvelope,
    ParsedResumeEnvelope,
)
from aihr.kernel.handoff import HandoffBus, HandoffEvent

from .builtin_seeds import BUILTIN_KB_DOCUMENTS, BUILTIN_OSS_FINGERPRINTS
from .indexer import (
    PIIViolationError,
    assert_deidentified_text,
    chunk_document,
    compute_skeleton_signature,
    digest_content,
    extract_skeleton_tokens,
)
from .retriever import EmbedderFn, HybridRetriever
from .store import KnowledgeStore


class KnowledgeDocumentRequest(BaseModel):
    doc_id: str | None = None
    asset_type: KnowledgeAssetType
    job_slug: str | None = "ai-agent-engineer"
    title: str
    content_text: str
    tags: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)
    source_ref: str = "manual"


class OssFingerprintRequest(BaseModel):
    fp_id: str | None = None
    upstream_repo_url: str
    repo_name: str
    signature_tokens: list[str] = Field(default_factory=list)
    key_paths: list[str] = Field(default_factory=list)


class KnowledgeHubService:
    def __init__(
        self,
        kernel: SQLiteKernel,
        depot: EnvelopeDepot,
        handoff_bus: HandoffBus,
        embedder: EmbedderFn | None = None,
    ) -> None:
        self.kernel = kernel
        self.depot = depot
        self.handoff_bus = handoff_bus
        self.embedder = embedder
        self.store = KnowledgeStore(kernel)
        self.retriever = HybridRetriever(self.store, embedder=embedder)

    def ensure_seeds(self) -> None:
        existing_ids = {d["doc_id"] for d in self.store.list_documents()}
        for seed in BUILTIN_KB_DOCUMENTS:
            if seed["doc_id"] not in existing_ids:
                self.ingest_document(
                    KnowledgeDocumentRequest(
                        doc_id=str(seed["doc_id"]),
                        asset_type=KnowledgeAssetType(str(seed["asset_type"])),
                        job_slug=str(seed["job_slug"]) if seed.get("job_slug") else None,
                        title=str(seed["title"]),
                        content_text=str(seed["content_text"]),
                        tags=list(seed.get("tags", [])),  # type: ignore[arg-type]
                        tech_stack=list(seed.get("tech_stack", [])),  # type: ignore[arg-type]
                        source_ref=str(seed.get("source_ref", "builtin_seed")),
                    ),
                    emit_event=False,
                )
        existing_fps = {fp["fp_id"] for fp in self.store.list_oss_fingerprints()}
        for fp in BUILTIN_OSS_FINGERPRINTS:
            if fp["fp_id"] not in existing_fps:
                self.store.save_oss_fingerprint(
                    fp_id=str(fp["fp_id"]),
                    upstream_repo_url=str(fp["upstream_repo_url"]),
                    repo_name=str(fp["repo_name"]),
                    signature_tokens=list(fp["signature_tokens"]),  # type: ignore[arg-type]
                    key_paths=list(fp["key_paths"]),  # type: ignore[arg-type]
                )

    def ingest_document(
        self,
        req: KnowledgeDocumentRequest,
        *,
        emit_event: bool = True,
    ) -> KnowledgeSyncEnvelope:
        # 硬红线：严禁明文手机号/邮箱/身份证流入知识库
        assert_deidentified_text(req.title + "\n" + req.content_text)

        doc_id = (req.doc_id or f"kb_{uuid.uuid4().hex[:10]}").strip()
        existing = self.store.get_document(doc_id)
        version = (int(existing["version"]) + 1) if existing is not None else 1
        status = "UPDATED" if existing is not None else "INDEXED"

        raw_chunks = chunk_document(req.content_text)
        chunk_rows: list[tuple[str, str, list[str], list[float] | None]] = []
        all_tokens: list[str] = []
        for idx, text in enumerate(raw_chunks):
            toks = extract_skeleton_tokens(req.title + " " + text)
            all_tokens.extend(toks)
            emb = self.embedder(text) if self.embedder is not None else None
            chunk_rows.append((f"{doc_id}_c{idx}", text, toks, emb))

        slice_tuple = None
        if req.asset_type in {
            KnowledgeAssetType.CANDIDATE_RESUME,
            KnowledgeAssetType.PROJECT_SLICE,
            KnowledgeAssetType.GOLD_BENCHMARK_RESUME,
            KnowledgeAssetType.TEMPLATE_AND_OSS_FINGERPRINT,
        }:
            sig = compute_skeleton_signature(all_tokens)
            slice_tuple = (f"sl_{doc_id}", req.content_text[:280], req.tech_stack, sig)

        self.store.save_document_with_chunks(
            doc_id=doc_id,
            asset_type=req.asset_type.value,
            job_slug=req.job_slug,
            title=req.title.strip(),
            content_text=req.content_text.strip(),
            tags=req.tags,
            tech_stack=req.tech_stack,
            source_ref=req.source_ref,
            version=version,
            status=status,
            chunks=chunk_rows,
            project_slice=slice_tuple,
        )

        sync_env = KnowledgeSyncEnvelope(
            doc_id=doc_id,
            asset_type=req.asset_type,
            job_slug=req.job_slug,
            source_ref=req.source_ref,
            title=req.title.strip(),
            tags=req.tags,
            tech_stack=req.tech_stack,
            content_digest=digest_content(req.content_text),
            index_status=status,  # type: ignore[arg-type]
            version=version,
        )
        self.depot.publish_envelope("KnowledgeSyncEnvelope", doc_id, status, "M9", sync_env, version=version)
        if emit_event:
            self.handoff_bus.emit(
                HandoffEventType.KNOWLEDGE_INDEXED,
                "M9",
                doc_id,
                f"资产「{sync_env.title}」（{sync_env.asset_type.value}）已完成三层切片索引",
            )
        return sync_env

    def query_knowledge(
        self,
        query_text: str,
        *,
        asset_types: list[str] | None = None,
        job_slug: str | None = None,
        top_k: int = 5,
    ) -> KnowledgeQueryResult:
        return self.retriever.query(
            query_text,
            asset_types=asset_types,
            job_slug=job_slug,
            top_k=top_k,
        )

    def promote_dossier_to_gold(self, candidate_id: str, note: str = "") -> KnowledgeSyncEnvelope:
        parsed = self.depot.require_parsed_resume(candidate_id, require_ok=True)
        dossier = self.depot.get_executive_dossier(candidate_id)
        summary = dossier.summary if dossier is not None else "人工标星晋升的优质脱敏样本"
        extra = f"\nHR 晋升注记：{note.strip()}" if note.strip() else ""
        content = (
            f"{summary}{extra}\n\n"
            f"【脱敏简历核心内容】\n{parsed.blind_eval_view.redacted_text[:1800]}"
        )
        return self.ingest_document(
            KnowledgeDocumentRequest(
                doc_id=f"kb_gold_{candidate_id}",
                asset_type=KnowledgeAssetType.GOLD_BENCHMARK_RESUME,
                job_slug=parsed.job_slug,
                title=f"优质标杆档案（{candidate_id[-6:]}）",
                content_text=content,
                tags=["优质标杆", "M8晋升"],
                tech_stack=[],
                source_ref=f"dossier:{candidate_id}",
            )
        )

    def compute_clusters(self) -> list[dict[str, Any]]:
        slices = self.store.fetch_all_slices()
        buckets: dict[str, list[dict[str, Any]]] = {}
        for s in slices:
            tokens = s["skeleton_signature"].split("|")
            # 使用前 3 个最高频骨架词作粗聚类桶
            key = "|".join(tokens[:3]) if tokens else "misc"
            buckets.setdefault(key, []).append(s)

        oss_fps = self.store.list_oss_fingerprints()
        clusters: list[dict[str, Any]] = []
        for idx, (sig_key, members) in enumerate(sorted(buckets.items(), key=lambda x: len(x[1]), reverse=True), start=1):
            joined = " ".join(m["title"] + " " + m["project_summary"] for m in members).lower()
            matched_oss = [
                fp["repo_name"]
                for fp in oss_fps
                if sum(1 for t in fp["signature_tokens"] if str(t).lower() in joined) >= 2
            ]
            clusters.append(
                {
                    "cluster_id": f"clu_{idx:02d}",
                    "skeleton_key": sig_key,
                    "member_count": len(members),
                    "matched_oss_repos": matched_oss,
                    "members": [{"doc_id": m["doc_id"], "title": m["title"], "asset_type": m["asset_type"]} for m in members],
                }
            )
        return clusters

    # ---------- HandoffBus 事件订阅处理器 ----------

    def on_resume_parsed(self, event: HandoffEvent) -> None:
        env = self.depot.get_latest_envelope("ParsedResumeEnvelope", event.subject_id, ParsedResumeEnvelope)
        if env is None or env.parse_status != "OK":
            return
        try:
            self.ingest_document(
                KnowledgeDocumentRequest(
                    doc_id=f"kb_res_{env.candidate_id}",
                    asset_type=KnowledgeAssetType.CANDIDATE_RESUME,
                    job_slug=env.job_slug,
                    title=f"脱敏历史简历切片（{env.candidate_id[-6:]}）",
                    content_text=env.blind_eval_view.redacted_text[:3000],
                    tags=["历史简历", "自动索引"],
                    tech_stack=[],
                    source_ref=f"m2:{env.candidate_id}",
                ),
                emit_event=True,
            )
        except PIIViolationError:
            # 防御性兜底：若仍意外残留 PII 则拒绝入库
            return

    def on_dossier_synthesized(self, event: HandoffEvent) -> None:
        dossier = self.depot.get_latest_envelope("ExecutiveDossierEnvelope", event.subject_id, ExecutiveDossierEnvelope)
        if dossier is None:
            return
        # 仅自动归档匿名化项目结论，优质标杆仍需 HR 显式点击晋升
        try:
            self.ingest_document(
                KnowledgeDocumentRequest(
                    doc_id=f"kb_dos_{dossier.candidate_id}",
                    asset_type=KnowledgeAssetType.PROJECT_SLICE,
                    job_slug=dossier.job_slug,
                    title=f"终审核验切片（{dossier.candidate_id[-6:]} · {dossier.verdict_tier.value}）",
                    content_text=f"{dossier.summary}\n原创度：{dossier.oss_originality_summary}\n产品体验：{dossier.product_ux_summary}",
                    tags=["终审切片", dossier.verdict_tier.value],
                    tech_stack=[],
                    source_ref=f"m8:{dossier.candidate_id}",
                ),
                emit_event=False,
            )
        except PIIViolationError:
            return

    def on_rule_published(self, event: HandoffEvent) -> None:
        from aihr.kernel.envelopes import EvolutionRuleEnvelope

        rule = self.depot.get_latest_envelope("EvolutionRuleEnvelope", event.subject_id, EvolutionRuleEnvelope)
        if rule is None or rule.status != "ACTIVE":
            return
        try:
            self.ingest_document(
                KnowledgeDocumentRequest(
                    doc_id=f"kb_rule_{rule.rule_id}_v{rule.version}",
                    asset_type=KnowledgeAssetType.FREEFORM_INTEL,
                    job_slug=rule.job_slug,
                    title=f"已批准演进经验：{rule.title} (v{rule.version})",
                    content_text=f"{rule.judgment_guide}\n正例：{'；'.join(rule.positive_examples)}\n反例：{'；'.join(rule.negative_examples)}",
                    tags=["演进规则", rule.status],
                    tech_stack=[],
                    source_ref=f"m10:{rule.rule_id}:v{rule.version}",
                ),
                emit_event=False,
            )
        except PIIViolationError:
            return
