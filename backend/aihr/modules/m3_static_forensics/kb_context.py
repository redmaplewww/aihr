# TRACE: M3-FN-03 / M3-DES-03 / M3-IMPL-03 / M3-DEMO-02 -> docs/modules/M3-static-forensics/functional.md
"""M3 联动 M9 知识库上下文召回器（融合全量简历正文 + 真实仓库目录树 + 依赖指纹，零横向 import）。"""

from __future__ import annotations

from typing import Any

from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import KnowledgeAssetType


def build_kb_comparison_context(
    depot: EnvelopeDepot,
    *,
    redacted_text: str,
    job_slug: str,
    repo_file_paths: list[str] | None = None,
    repo_dependencies: list[str] | None = None,
    background_cues: list[str] | None = None,
    top_k: int = 5,
) -> dict[str, Any]:
    """拉取相似模板/开源指纹/历史简历与优质标杆样本（覆盖完整简历与仓库目录骨架，防 1200 字截断漏检）。"""
    parts: list[str] = [(redacted_text or "")[:6000]]
    if repo_file_paths:
        parts.append("REPO_TREE: " + " ".join(repo_file_paths[:80]))
    if repo_dependencies:
        parts.append("REPO_DEPS: " + " ".join(repo_dependencies[:35]))
    if background_cues:
        parts.append("BG_CUES: " + " ； ".join(background_cues[:8]))
    composite_query = "\n".join(p for p in parts if p.strip())

    sim_res = depot.query_knowledge(
        composite_query,
        asset_types=[
            KnowledgeAssetType.TEMPLATE_AND_OSS_FINGERPRINT.value,
            KnowledgeAssetType.CANDIDATE_RESUME.value,
            KnowledgeAssetType.PROJECT_SLICE.value,
            KnowledgeAssetType.TECH_STACK_GRAPH.value,
            KnowledgeAssetType.FREEFORM_INTEL.value,
        ],
        job_slug=job_slug,
        top_k=top_k,
    )
    gold_res = depot.query_knowledge(
        composite_query,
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
