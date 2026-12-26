# TRACE: M3-FN-03 / M3-DES-03 / M3-IMPL-03 / M3-DEMO-02 -> docs/modules/M3-static-forensics/functional.md
"""M3 联动 M9 知识库上下文召回器（严格通过 M0 KnowledgeBasePort，零横向 import）。"""

from __future__ import annotations

from typing import Any

from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import KnowledgeAssetType


def build_kb_comparison_context(
    depot: EnvelopeDepot,
    *,
    redacted_text: str,
    job_slug: str,
    top_k: int = 4,
) -> dict[str, Any]:
    """分别拉取相似模板/开源指纹/历史简历与优质标杆样本，供 M3 LLM 语义裁定。"""
    query_snippet = redacted_text[:1200]
    sim_res = depot.query_knowledge(
        query_snippet,
        asset_types=[
            KnowledgeAssetType.TEMPLATE_AND_OSS_FINGERPRINT.value,
            KnowledgeAssetType.CANDIDATE_RESUME.value,
            KnowledgeAssetType.PROJECT_SLICE.value,
            KnowledgeAssetType.TECH_STACK_GRAPH.value,
        ],
        job_slug=job_slug,
        top_k=top_k,
    )
    gold_res = depot.query_knowledge(
        query_snippet,
        asset_types=[KnowledgeAssetType.GOLD_BENCHMARK_RESUME.value],
        job_slug=job_slug,
        top_k=2,
    )
    matched_upstream_urls = list(
        dict.fromkeys(h.upstream_repo_url for h in sim_res.hits if h.upstream_repo_url)
    )
    return {
        "retrieval_mode": sim_res.retrieval_mode,
        "similar_hits": [h.model_dump(mode="json") for h in sim_res.hits],
        "gold_benchmarks": [h.model_dump(mode="json") for h in gold_res.hits],
        "matched_upstream_urls": matched_upstream_urls,
    }
