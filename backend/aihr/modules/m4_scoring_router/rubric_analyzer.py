# TRACE: M4-FN-01 / M4-DES-01 / M4-IMPL-01 / M4-DEMO-01 -> docs/modules/M4-scoring-router/functional.md
"""M4 原文引证强校验与客观仓库/盲盒实测硬锚定评估器。"""

from __future__ import annotations

from typing import Any

from aihr.kernel.envelopes import (
    BlueprintSnapshot,
    DimensionScore,
    ForensicLedgerEnvelope,
    OriginalityTier,
    RepoAuditItem,
)

_SKIPPED_UX_STATUSES = {"SKIPPED_NO_REPO", "NOT_RUN", "DOCKER_UNAVAILABLE", "QUARANTINE_RETRY"}
_FAILED_UX_STATUSES = {"BUILD_FAILED", "BOOT_TIMEOUT", "BOOT_ERROR", "UX_AGENT_CONTRACT_ERROR"}


def verify_quote_in_source(quote: str, source_text: str) -> bool:
    q = (quote or "").strip()
    if len(q) < 4:
        return False
    return q.lower() in (source_text or "").lower()


def _cap_repo_originality_level(raw_level: int, verified_repos: list[RepoAuditItem]) -> tuple[int, str]:
    tiers = {r.originality_tier for r in verified_repos}
    best_repo = verified_repos[0]
    contrib = ""
    if best_repo.oss_upstream_diff and best_repo.oss_upstream_diff.llm_contribution_assessment:
        contrib = best_repo.oss_upstream_diff.llm_contribution_assessment
    elif best_repo.git_forensics.get("llm_contribution_assessment"):
        contrib = str(best_repo.git_forensics["llm_contribution_assessment"])

    if tiers == {OriginalityTier.OSS_COSMETIC_FORK}:
        net = best_repo.oss_upstream_diff.net_changed_files if best_repo.oss_upstream_diff else 0
        capped = 0 if net == 0 else min(raw_level, 1)
        return capped, contrib or f"上游真实 git diff 核实为套壳/轻改（净改动 {net} 文件）"
    if OriginalityTier.ORIGINAL_FULL_PROJECT in tiers or OriginalityTier.OSS_SUBSTANTIVE_CONTRIBUTION in tiers:
        return max(raw_level, 2), contrib or f"已核实真实代码仓：{best_repo.repo_url}"
    if OriginalityTier.ORIGINAL_PERSONAL_TOY in tiers:
        return max(min(raw_level, 3), 2), contrib or f"已核实个人真实自研小工具：{best_repo.repo_url}"
    return raw_level, contrib


def _resolve_blind_ux_level(raw_level: int, verified_repos: list[RepoAuditItem]) -> tuple[bool, int, str]:
    """返回 (is_missing, effective_level, objective_quote)。未运行容器时标 is_missing=True 防简历吹牛冒充实测。"""
    ux_reports = [r.docker_blind_ux_report for r in verified_repos if r.docker_blind_ux_report is not None]
    if not ux_reports:
        return False, raw_level, "仓库审计已完成"

    active_ux = [u for u in ux_reports if u.boot_status not in _SKIPPED_UX_STATUSES]
    if not active_ux:
        return True, 0, ""

    booted = [u for u in active_ux if u.boot_status == "BOOTED"]
    if not booted:
        bad = active_ux[0]
        lvl = 0 if bad.boot_status == "BUILD_FAILED" else min(raw_level, 1)
        return False, lvl, f"容器实测启动失败（{bad.boot_status}）"

    u = booted[0]
    avg_ux = (
        u.journey_score + u.logic_score + u.ux_score + u.error_recovery_score + u.completeness_score
    ) / 5.0
    if avg_ux >= 80.0:
        obj_lvl = 3
    elif avg_ux >= 60.0:
        obj_lvl = 2
    elif avg_ux >= 35.0:
        obj_lvl = 1
    else:
        obj_lvl = 0
    return False, obj_lvl, f"Docker 盲盒用户实测五维均分 {avg_ux:.1f}"


def _cap_agentops_level(raw_level: int, verified_repos: list[RepoAuditItem]) -> tuple[bool, int, str]:
    """返回 (has_objective_ops, effective_level, objective_quote)。"""
    ops_list = [
        r.agentops_tier_and_checks
        for r in verified_repos
        if r.agentops_tier_and_checks is not None and r.agentops_tier_and_checks.tier != "UNVERIFIED"
    ]
    if not ops_list:
        return False, raw_level, ""

    ops = ops_list[0]
    secret_failed = any(
        str(ck.get("check_id")) == "OPS-01" and not bool(ck.get("passed", True))
        for ck in (ops.triggered_checks or [])
    )
    if secret_failed:
        return True, 0, "仓库 AgentOPS 检出疑似明文密钥硬编码"
    if ops.score >= 85.0 and not ops.readme_vs_runtime_gaps:
        obj_cap = 3
    elif ops.score >= 60.0:
        obj_cap = 2
    else:
        obj_cap = 1
    eff = min(max(raw_level, 1 if ops.score >= 40.0 else 0), obj_cap)
    return True, eff, f"AgentOPS {ops.tier} 档体检得分 {ops.score}"


def build_verified_dimension_scores(
    blueprint: BlueprintSnapshot,
    forensic: ForensicLedgerEnvelope,
    redacted_text: str,
) -> list[DimensionScore]:
    """逐项核验简历维度原文引证，并用真实仓库 git diff / AgentOPS / Docker 盲盒实测硬锚定工程维度。"""
    raw_assessments: list[dict[str, Any]] = list(
        forensic.mandatory_five_reviews.get("_dimension_assessments") or []
    )
    by_dim: dict[str, dict[str, Any]] = {
        str(a.get("dim_id")): a for a in raw_assessments if a.get("dim_id")
    }

    verified_repos = [a for a in forensic.repo_audits if a.originality_tier != OriginalityTier.NO_PUBLIC_REPO]
    has_repo = len(verified_repos) > 0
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
        raw_level = max(0, min(3, int(item.get("raw_level", 1)))) if item is not None else 1
        quote = str(item.get("evidence_quote", "")).strip() if item is not None else ""

        if dim.dim_id == "dim_product_ux" and has_repo:
            ux_missing, ux_lvl, ux_quote = _resolve_blind_ux_level(raw_level, verified_repos)
            if ux_missing:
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
            results.append(
                DimensionScore(
                    dim_id=dim.dim_id,
                    title=dim.title,
                    raw_level=raw_level,
                    effective_level=ux_lvl,
                    evidence_quote=quote or ux_quote,
                    downgraded=False,
                    raw_weight=dim.weight,
                    effective_weight=dim.weight,
                    is_missing=False,
                )
            )
            continue

        if dim.dim_id == "dim_repo_originality" and has_repo:
            orig_lvl, orig_quote = _cap_repo_originality_level(raw_level, verified_repos)
            results.append(
                DimensionScore(
                    dim_id=dim.dim_id,
                    title=dim.title,
                    raw_level=raw_level,
                    effective_level=orig_lvl,
                    evidence_quote=quote or orig_quote,
                    downgraded=False,
                    raw_weight=dim.weight,
                    effective_weight=dim.weight,
                    is_missing=False,
                )
            )
            continue

        if dim.dim_id == "dim_agent_ops" and has_repo:
            has_obj_ops, ops_lvl, ops_quote = _cap_agentops_level(raw_level, verified_repos)
            if has_obj_ops:
                results.append(
                    DimensionScore(
                        dim_id=dim.dim_id,
                        title=dim.title,
                        raw_level=raw_level,
                        effective_level=ops_lvl,
                        evidence_quote=quote or ops_quote,
                        downgraded=False,
                        raw_weight=dim.weight,
                        effective_weight=dim.weight,
                        is_missing=False,
                    )
                )
                continue

        if item is None:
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
