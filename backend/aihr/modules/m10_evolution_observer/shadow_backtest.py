# TRACE: M10-FN-03 / M10-DES-03 / M10-IMPL-03 / M10-DEMO-02 -> docs/modules/M10-evolution-observer/functional.md
"""M10 影子回放防误杀校验器（在 M9 历史简历与优质标杆库上试跑新规则提案）。"""

from __future__ import annotations

import uuid
from typing import Any

from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import KnowledgeAssetType, ShadowBacktestResult

from .store import EvolutionStore


def _extract_probe_terms(proposal: dict[str, Any]) -> list[str]:
    examples = proposal.get("examples") or {}
    terms = [str(t).strip().lower() for t in (examples.get("match_keywords") or []) if str(t).strip()]
    if not terms:
        for ex in examples.get("negative_examples") or []:
            tok = str(ex).strip().lower()
            if len(tok) >= 2:
                terms.append(tok[:24])
    if not terms:
        title = str(proposal.get("title") or "").strip().lower()
        if title:
            terms.append(title[:16])
    return terms


def run_shadow_backtest(
    *,
    proposal_id: str,
    depot: EnvelopeDepot,
    store: EvolutionStore,
) -> dict[str, Any]:
    proposal = store.get_proposal(proposal_id)
    if proposal is None:
        raise KeyError(f"未找到规则提案：{proposal_id}")

    terms = _extract_probe_terms(proposal)
    query_str = " ".join(terms) or str(proposal["title"])

    # 通过 M0 KnowledgeBasePort 拉取历史简历与优质标杆库（零直查 m9 表）
    hist_res = depot.query_knowledge(
        query_str,
        asset_types=[KnowledgeAssetType.CANDIDATE_RESUME.value],
        job_slug=proposal["job_slug"],
        top_k=20,
    )
    gold_res = depot.query_knowledge(
        query_str,
        asset_types=[KnowledgeAssetType.GOLD_BENCHMARK_RESUME.value],
        job_slug=proposal["job_slug"],
        top_k=20,
    )

    def _matches(text: str) -> bool:
        tl = text.lower()
        return any(t in tl for t in terms)

    caught_risks = [h.doc_id for h in hist_res.hits if _matches(h.title + " " + h.excerpt)]
    gold_fps = [g.doc_id for g in gold_res.hits if _matches(g.title + " " + g.excerpt)]

    gold_total = max(len(gold_res.hits), 1)
    fp_rate = round(len(gold_fps) / gold_total, 4) if gold_res.hits else 0.0
    sample_size = len(hist_res.hits) + len(gold_res.hits)

    risk_flag = "RED_CARD_FP_RISK" if fp_rate > 0.0 else "PASS_LOW_FP_RISK"
    bt = ShadowBacktestResult(
        caught_risk_count=len(caught_risks),
        gold_false_positive_rate=fp_rate,
        sample_size=sample_size,
    )
    detail = {
        **bt.model_dump(mode="json"),
        "risk_flag": risk_flag,
        "caught_doc_ids": caught_risks,
        "gold_fp_doc_ids": gold_fps,
        "probe_terms": terms,
    }
    store.save_shadow_run(
        run_id=f"sbt_{uuid.uuid4().hex[:10]}",
        proposal_id=proposal_id,
        caught_risk_count=bt.caught_risk_count,
        gold_false_positive_rate=bt.gold_false_positive_rate,
        sample_size=bt.sample_size,
        detail=detail,
    )
    store.save_proposal(
        proposal_id=proposal_id,
        job_slug=proposal["job_slug"],
        target_stage=proposal["target_stage"],
        title=proposal["title"],
        judgment_guide=proposal["judgment_guide"],
        examples=proposal["examples"],
        backtest=detail,
        status=risk_flag,
    )
    return detail
