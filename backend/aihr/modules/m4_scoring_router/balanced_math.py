# TRACE: M4-FN-02 / M4-DES-02 / M4-IMPL-02 / M4-DEMO-02 -> docs/modules/M4-scoring-router/functional.md
"""M4 六维防单点失衡数学引擎（Iterative Cap <= 25%、同类扣分递减、无仓平滑重归一）。"""

from __future__ import annotations

from dataclasses import dataclass

from aihr.kernel.envelopes import ConfidenceAdjustment, DimensionScore

_DECAY_SCHEDULE = (1.0, 0.5, 0.25)


@dataclass(frozen=True)
class BalancedScoreResult:
    dimension_scores: list[DimensionScore]
    weight_cap_verified: bool
    coverage_ratio: str
    adjustments: list[ConfidenceAdjustment]
    capability_score: float
    authenticity_confidence: float
    total_balanced_score: float


def compute_capped_weights(
    raw_weights: dict[str, float],
    *,
    max_dim_weight: float = 0.25,
) -> dict[str, float]:
    """Iterative Cap 重归一化：保证任一维度有效权重绝不超过 max_dim_weight。"""
    if not raw_weights:
        return {}
    keys = list(raw_weights.keys())
    positive = {k: max(0.0, float(v)) for k, v in raw_weights.items()}
    total = sum(positive.values())
    if total <= 0:
        eq = 1.0 / len(keys)
        positive = {k: eq for k in keys}
    else:
        positive = {k: v / total for k, v in positive.items()}

    # 若有效维度数足够覆盖 1.0，则精确守恒归一化并硬封顶 max_dim_weight
    if len(keys) * max_dim_weight >= 1.0 - 1e-9:
        fixed: dict[str, float] = {}
        remaining = dict(positive)
        for _ in range(len(keys) + 1):
            over = [k for k, v in remaining.items() if v > max_dim_weight + 1e-9]
            if not over:
                break
            for k in over:
                fixed[k] = max_dim_weight
                remaining.pop(k)
            rem_budget = max(0.0, 1.0 - sum(fixed.values()))
            rem_sum = sum(remaining.values())
            if rem_sum <= 0 or not remaining:
                break
            remaining = {k: (v / rem_sum) * rem_budget for k, v in remaining.items()}
        merged = {**remaining, **fixed}
        return {k: round(min(max_dim_weight, merged[k]), 6) for k in keys}

    # 有效维度过少（< 4 维）时，仍严格遵守单维 <= max_dim_weight，总分按实际权重和重标定
    return {k: round(min(max_dim_weight, v), 6) for k, v in positive.items()}


def apply_adjustment_guardrails(
    raw_adjustments: list[ConfidenceAdjustment],
    *,
    max_single_penalty: float = 8.0,
    max_toy_bonus: float = 10.0,
) -> list[ConfidenceAdjustment]:
    """同类负向信号按 1.0 -> 0.5 -> 0.25 递减衰减并单信号封顶；原创 Toy 提权封顶。"""
    seen_neg_family: dict[str, int] = {}
    total_bonus = 0.0
    out: list[ConfidenceAdjustment] = []

    for adj in raw_adjustments:
        if adj.delta < 0:
            family = adj.code.split(":")[0]
            occ = seen_neg_family.get(family, 0)
            decay = _DECAY_SCHEDULE[occ] if occ < len(_DECAY_SCHEDULE) else 0.25
            seen_neg_family[family] = occ + 1
            capped_abs = min(abs(float(adj.delta)), max_single_penalty)
            eff_delta = -round(capped_abs * decay, 2)
            out.append(
                ConfidenceAdjustment(
                    code=adj.code,
                    delta=eff_delta,
                    decay_factor=decay,
                    reason=adj.reason,
                )
            )
        elif adj.delta > 0:
            remain = max(0.0, max_toy_bonus - total_bonus)
            eff_bonus = round(min(float(adj.delta), remain), 2)
            total_bonus += eff_bonus
            out.append(
                ConfidenceAdjustment(
                    code=adj.code,
                    delta=eff_bonus,
                    decay_factor=1.0,
                    reason=adj.reason,
                )
            )
        else:
            out.append(adj)
    return out


def compute_balanced_score(
    dim_inputs: list[DimensionScore],
    adjustments: list[ConfidenceAdjustment],
    *,
    max_dim_weight: float = 0.25,
    max_single_penalty: float = 8.0,
    max_toy_bonus: float = 10.0,
) -> BalancedScoreResult:
    """融合六维有效评分、护栏重归一化权重与衰减加减分。"""
    total_dims = len(dim_inputs)
    present = [d for d in dim_inputs if not d.is_missing]
    raw_weights = {d.dim_id: d.raw_weight for d in present}
    eff_weights = compute_capped_weights(raw_weights, max_dim_weight=max_dim_weight)

    updated_dims: list[DimensionScore] = []
    for d in dim_inputs:
        ew = 0.0 if d.is_missing else eff_weights.get(d.dim_id, 0.0)
        updated_dims.append(d.model_copy(update={"effective_weight": ew}))

    active_weight_sum = sum(d.effective_weight for d in updated_dims if not d.is_missing)
    if active_weight_sum > 0:
        # 0..3 档线性映射为 0..100
        weighted_sum = sum((d.effective_level / 3.0) * 100.0 * d.effective_weight for d in updated_dims if not d.is_missing)
        capability_score = round(weighted_sum / active_weight_sum, 2)
    else:
        capability_score = 0.0

    guarded_adjustments = apply_adjustment_guardrails(
        adjustments,
        max_single_penalty=max_single_penalty,
        max_toy_bonus=max_toy_bonus,
    )
    bonus_sum = sum(a.delta for a in guarded_adjustments if a.delta > 0)
    penalty_sum = sum(a.delta for a in guarded_adjustments if a.delta < 0)

    # 真实性置信度从 80 基准出发，叠加正负证据修正（绝不因单个信号直接归零）
    forensic_dim = next((d for d in updated_dims if d.dim_id == "dim_llm_forensics" and not d.is_missing), None)
    auth_base = 60.0 + (forensic_dim.effective_level / 3.0) * 35.0 if forensic_dim is not None else 75.0
    authenticity_confidence = round(max(10.0, min(100.0, auth_base + penalty_sum)), 2)

    # 融合总分：能力 80% + 真实性置信度 20% + 受控原创提权加分
    total_balanced = round(
        max(0.0, min(100.0, capability_score * 0.8 + authenticity_confidence * 0.2 + bonus_sum)),
        2,
    )
    weight_cap_ok = all(d.effective_weight <= max_dim_weight + 1e-4 for d in updated_dims)

    return BalancedScoreResult(
        dimension_scores=updated_dims,
        weight_cap_verified=weight_cap_ok,
        coverage_ratio=f"{len(present)}/{total_dims}",
        adjustments=guarded_adjustments,
        capability_score=capability_score,
        authenticity_confidence=authenticity_confidence,
        total_balanced_score=total_balanced,
    )
