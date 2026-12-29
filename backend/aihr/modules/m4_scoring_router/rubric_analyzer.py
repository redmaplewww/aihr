# TRACE: M4-FN-01 / M4-DES-01 / M4-IMPL-01 / M4-DEMO-01 -> docs/modules/M4-scoring-router/functional.md
"""M4 原文引证强校验评估器：假引证或未命中原文的高档评分强制降回 1 档。"""

from __future__ import annotations

import math
from typing import Any

from aihr.kernel.envelopes import BlueprintSnapshot, DimensionScore, ForensicLedgerEnvelope, OriginalityTier


def verify_quote_in_source(quote: str, source_text: str) -> bool:
    q = (quote or "").strip()
    if len(q) < 4:
        return False
    return q.lower() in (source_text or "").lower()


def _coerce_raw_level(value: Any, default: int = 1) -> int:
    """防御性收敛 LLM 输出的维度档位，避免 None/非数字/布尔值触发未捕获异常。"""
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, int):
        level = value
    elif isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return default
        level = int(round(value))
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            return default
        try:
            parsed = float(text)
        except ValueError:
            return default
        if math.isnan(parsed) or math.isinf(parsed):
            return default
        level = int(round(parsed))
    else:
        return default
    return max(0, min(3, level))


def build_verified_dimension_scores(
    blueprint: BlueprintSnapshot,
    forensic: ForensicLedgerEnvelope,
    redacted_text: str,
) -> list[DimensionScore]:
    """逐项核验维度引证是否真实命中 M2 盲评原文，并对缺失仓库维标记 is_missing=True。"""
    raw_assessments_val = forensic.mandatory_five_reviews.get("_dimension_assessments")
    raw_assessments: list[dict[str, Any]] = (
        [a for a in raw_assessments_val if isinstance(a, dict)]
        if isinstance(raw_assessments_val, list)
        else []
    )
    by_dim: dict[str, dict[str, Any]] = {
        str(a.get("dim_id")): a for a in raw_assessments if a.get("dim_id")
    }

    has_repo = any(a.originality_tier != OriginalityTier.NO_PUBLIC_REPO for a in forensic.repo_audits)
    results: list[DimensionScore] = []

    for dim in blueprint.rubric_dimensions:
        is_repo_dim = dim.dim_id in {"dim_repo_originality", "dim_product_ux"}
        if is_repo_dim and not has_repo:
            results.append(
                DimensionScore(
                    dim_id=dim.dim_id,
                    title=dim.title,
                    raw_level=0,
                    effective_level=0,
                    evidence_quote="",
                    downgraded=False,
                    raw_weight=dim.weight,
                    effective_weight=0.0,
                    is_missing=True,
                )
            )
            continue

        item = by_dim.get(dim.dim_id)
        if item is None:
            # 未显式返回时给温和中性兜底（1 档）而非清零
            results.append(
                DimensionScore(
                    dim_id=dim.dim_id,
                    title=dim.title,
                    raw_level=1,
                    effective_level=1,
                    evidence_quote="",
                    downgraded=False,
                    raw_weight=dim.weight,
                    effective_weight=dim.weight,
                    is_missing=False,
                )
            )
            continue

        raw_level = _coerce_raw_level(item.get("raw_level", 1))
        quote = str(item.get("evidence_quote") or "").strip()
        quote_valid = verify_quote_in_source(quote, redacted_text)

        # 引证强校验：声称 ≥2 档但引证不在盲评原文中，强压回 1 档
        if raw_level >= 2 and not quote_valid:
            eff_level = 1
            downgraded = True
        else:
            eff_level = raw_level
            downgraded = False

        results.append(
            DimensionScore(
                dim_id=dim.dim_id,
                title=dim.title,
                raw_level=raw_level,
                effective_level=eff_level,
                evidence_quote=quote,
                downgraded=downgraded,
                raw_weight=dim.weight,
                effective_weight=dim.weight,
                is_missing=False,
            )
        )
    return results
