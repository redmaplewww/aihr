# TRACE: M9-FN-02 / M9-DES-02 / M9-IMPL-02 / M9-DEMO-02 -> docs/modules/M9-knowledge-hub/functional.md
"""M9 三层混合召回器（向量语义 / 本地 BM25 + 骨架重合 + 开源指纹命中），永不机械定罪。"""

from __future__ import annotations

import math
from collections import Counter
from typing import Callable

from aihr.kernel.envelopes import KnowledgeAssetType, KnowledgeQueryHit, KnowledgeQueryResult

from .indexer import extract_skeleton_tokens
from .store import KnowledgeStore

EmbedderFn = Callable[[str], list[float]]


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def _bm25_score(query_tokens: list[str], doc_tokens: list[str], df: dict[str, int], total_docs: int, avgdl: float) -> float:
    if not query_tokens or not doc_tokens:
        return 0.0
    k1 = 1.5
    b = 0.75
    dl = len(doc_tokens)
    tf_map = Counter(doc_tokens)
    score = 0.0
    for q in set(query_tokens):
        tf = tf_map.get(q, 0)
        if tf == 0:
            continue
        n_q = df.get(q, 0)
        idf = math.log(1.0 + (total_docs - n_q + 0.5) / (n_q + 0.5))
        denom = tf + k1 * (1.0 - b + b * dl / max(avgdl, 1.0))
        score += idf * (tf * (k1 + 1.0)) / denom
    return score


class HybridRetriever:
    def __init__(self, store: KnowledgeStore, embedder: EmbedderFn | None = None) -> None:
        self.store = store
        self.embedder = embedder

    def query(
        self,
        query_text: str,
        *,
        asset_types: list[str] | None = None,
        job_slug: str | None = None,
        top_k: int = 5,
    ) -> KnowledgeQueryResult:
        q_tokens = extract_skeleton_tokens(query_text)
        q_lower = query_text.lower()
        q_emb = self.embedder(query_text) if self.embedder is not None else None
        retrieval_mode = "hybrid_vector_bm25_skeleton" if q_emb is not None else "local_bm25_skeleton"

        chunks = self.store.fetch_all_chunks()
        if asset_types:
            allowed = {str(a) for a in asset_types}
            chunks = [c for c in chunks if c["asset_type"] in allowed]
        if job_slug:
            chunks = [c for c in chunks if c["job_slug"] in (None, "", job_slug)]

        # 计算文档频次与平均长度
        df: dict[str, int] = {}
        total_len = 0
        for c in chunks:
            toks = c["tokens"]
            total_len += len(toks)
            for t in set(toks):
                df[t] = df.get(t, 0) + 1
        avgdl = (total_len / len(chunks)) if chunks else 1.0

        # 开源指纹命中检查（同时比对骨架特征词 signature_tokens 与真实仓库目录树 key_paths）
        oss_fps = self.store.list_oss_fingerprints()
        q_norm_paths = q_lower.replace("\\", "/")
        matched_fp_by_url: dict[str, float] = {}
        matched_fp_detail_by_url: dict[str, str] = {}
        for fp in oss_fps:
            fp_toks = [str(t).lower() for t in fp["signature_tokens"]]
            fp_paths = [str(p).lower().replace("\\", "/").strip("/") for p in fp.get("key_paths", []) if str(p).strip()]
            hit_toks = [t for t in fp_toks if t in q_lower or t in q_tokens]
            hit_paths = [p for p in fp_paths if p and p in q_norm_paths]
            tok_ratio = (len(hit_toks) / len(fp_toks)) if fp_toks else 0.0
            path_ratio = (len(hit_paths) / len(fp_paths)) if fp_paths else 0.0
            if len(hit_paths) >= 1 or len(hit_toks) >= 2 or tok_ratio >= 0.34:
                conf = min(1.0, tok_ratio * 0.65 + path_ratio * 0.75 + (0.35 if hit_paths else 0.25))
                matched_fp_by_url[fp["upstream_repo_url"]] = round(conf, 4)
                detail_parts: list[str] = []
                if hit_paths:
                    detail_parts.append(f"命中上游核心目录/文件：{', '.join(hit_paths)}")
                if hit_toks:
                    detail_parts.append(f"命中骨架特征词：{', '.join(hit_toks)}")
                matched_fp_detail_by_url[fp["upstream_repo_url"]] = "；".join(detail_parts)

        best_by_doc: dict[str, KnowledgeQueryHit] = {}
        q_set = set(q_tokens)

        for c in chunks:
            toks = c["tokens"]
            bm = _bm25_score(q_tokens, toks, df, max(len(chunks), 1), avgdl)
            jaccard = (len(q_set & set(toks)) / len(q_set | set(toks))) if (q_set and toks) else 0.0
            vec = _cosine(q_emb, c["embedding"]) if (q_emb is not None and c["embedding"]) else 0.0
            combined = bm * 0.65 + jaccard * 2.5 + vec * 3.0

            upstream_url = ""
            src = c["source_ref"]
            if src.startswith("http"):
                upstream_url = src
            # 若文档关联热门开源指纹且查询命中该指纹，补强召回与 upstream_repo_url
            for fp in oss_fps:
                if fp["upstream_repo_url"] in matched_fp_by_url:
                    fp_name = fp["repo_name"].lower()
                    if fp_name in c["title"].lower() or fp_name in c["chunk_text"].lower() or src == fp["upstream_repo_url"]:
                        upstream_url = fp["upstream_repo_url"]
                        combined += matched_fp_by_url[fp["upstream_repo_url"]] * 2.2

            if combined <= 0.05 and not asset_types:
                continue

            doc_id = c["doc_id"]
            score_val = round(float(combined), 4)
            prev = best_by_doc.get(doc_id)
            if prev is None or score_val > prev.score:
                best_by_doc[doc_id] = KnowledgeQueryHit(
                    doc_id=doc_id,
                    asset_type=KnowledgeAssetType(c["asset_type"]),
                    title=c["title"],
                    excerpt=c["chunk_text"][:220],
                    score=score_val,
                    upstream_repo_url=upstream_url,
                    tags=c["tags"],
                )

        # 若有开源指纹直接命中但文档库未匹配，也直接把指纹作为候选返回给 M3
        if not asset_types or KnowledgeAssetType.TEMPLATE_AND_OSS_FINGERPRINT.value in asset_types:
            existing_urls = {h.upstream_repo_url for h in best_by_doc.values() if h.upstream_repo_url}
            for fp in oss_fps:
                url = fp["upstream_repo_url"]
                if url in matched_fp_by_url and url not in existing_urls:
                    hit_detail = matched_fp_detail_by_url.get(url) or (
                        f"命中关键骨架词：{', '.join(fp['signature_tokens'])}；核心目录：{', '.join(fp['key_paths'])}"
                    )
                    best_by_doc[fp["fp_id"]] = KnowledgeQueryHit(
                        doc_id=fp["fp_id"],
                        asset_type=KnowledgeAssetType.TEMPLATE_AND_OSS_FINGERPRINT,
                        title=f"开源指纹：{fp['repo_name']}",
                        excerpt=hit_detail,
                        score=round(matched_fp_by_url[url] * 3.0, 4),
                        upstream_repo_url=url,
                        tags=["开源指纹", fp["repo_name"]],
                    )

        hits = sorted(best_by_doc.values(), key=lambda x: x.score, reverse=True)[: max(1, top_k)]
        return KnowledgeQueryResult(retrieval_mode=retrieval_mode, hits=hits)
