# TRACE: M7-FN-02 / M7-FN-03 / M7-DES-02 / M7-DES-03 / M7-IMPL-02 / M7-IMPL-03 -> docs/modules/M7-redblue-interview/functional.md
"""M7 七层四维立体深挖状态机（D1..D7）与四源跨关弹药装配器。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aihr.kernel.envelopes import ExamAssessmentEnvelope, ForensicLedgerEnvelope

from .playbooks import DEFAULT_BAIT_STATEMENT

LAYER_ORDER: tuple[str, ...] = (
    "D1_OWNERSHIP",
    "D2_SCALE_MATH",
    "D3_SCAR_TRADEOFF",
    "D4_COUNTERFACTUAL",
    "D5_WHITEBOARD_PSEUDOCODE",
    "D6_PRINCIPLE_BAIT",
    "D7_CROSS_SOURCE_CONFRONT",
)


def assemble_four_source_ammo(
    forensic: ForensicLedgerEnvelope | None,
    exam: ExamAssessmentEnvelope | None,
    *,
    topic_fallback: str = "AI Agent 工具编排系统",
) -> dict[str, Any]:
    """合围四源证据弹药：M3/M9 疑点、开源 git diff、Docker 盲测 Bug、M6 笔试设计笔记。"""
    anchors: list[dict[str, str]] = []
    primary_topic = topic_fallback

    if forensic is not None:
        proj = str(forensic.mandatory_five_reviews.get("_primary_project_title") or "").strip()
        if proj:
            primary_topic = proj
        # 源 1：M3 审查疑点 + M9 相似雷同项
        for h in forensic.initial_hypotheses[:3]:
            anchors.append(
                {
                    "source": "M3_M9_HYPOTHESIS",
                    "label": f"M3/M9 疑点（{h.get('topic', '项目细节')}）",
                    "detail": str(h.get("suspicion") or h.get("claim") or ""),
                }
            )
        kb_verdict = str(forensic.kb_similarity_and_benchmark.get("verdict") or "")
        if kb_verdict == "TEMPLATE_COPY":
            anchors.append(
                {
                    "source": "M9_TEMPLATE_SIM",
                    "label": "M9 知识库相似模板",
                    "detail": "知识库召回了高度相似的常见开源/培训班骨架，需核清本人独创模块",
                }
            )
        # 源 2 & 3：开源库真实 git diff + Docker 盲盒用户 Bug
        for audit in forensic.repo_audits:
            if audit.oss_upstream_diff is not None:
                anchors.append(
                    {
                        "source": "M3_OSS_GIT_DIFF",
                        "label": f"开源对比 git diff（{audit.oss_upstream_diff.upstream_repo}）",
                        "detail": f"净改动文件数 {audit.oss_upstream_diff.net_changed_files}；摘要：{audit.oss_upstream_diff.diff_summary[:180]}",
                    }
                )
            if audit.docker_blind_ux_report is not None and audit.docker_blind_ux_report.found_bugs:
                anchors.append(
                    {
                        "source": "M3_DOCKER_BLIND_UX",
                        "label": "Docker 盲盒用户实测 Bug",
                        "detail": "；".join(audit.docker_blind_ux_report.found_bugs[:3]),
                    }
                )

    # 源 4：M6 笔试代码与短设计笔记
    if exam is not None and exam.design_notes:
        anchors.append(
            {
                "source": "M6_EXAM_DESIGN_NOTES",
                "label": "M6 18 分钟笔试设计笔记",
                "detail": "；".join(exam.design_notes[:3]),
            }
        )

    return {
        "primary_topic": primary_topic,
        "anchors": anchors,
        "source_count": len({a["source"] for a in anchors}),
    }


@dataclass(frozen=True)
class PlannerDecision:
    next_layer: str
    follow_up_mode: str  # NORMAL | ANTI_EVASION | CONFRONT | BAIT
    anchor_detail: str
    hypothesis_status: str  # PROBING | RESOLVED | EVADED
    should_finish: bool


def decide_next_step(
    *,
    current_layer: str,
    layer_idx: int,
    consecutive_evasions: int,
    answer_verdict: str,
    ammo: dict[str, Any],
    turn_count: int,
    max_turns: int = 8,
    has_pending_contradiction: bool = False,
) -> PlannerDecision:
    """确定性状态机迁移：空话死磕不跳题，连续闪避锁死 EVADED，发现矛盾直切 D7 对质。"""
    anchors = list(ammo.get("anchors") or [])
    confront_anchor = anchors[0]["detail"] if anchors else ""

    if turn_count >= max_turns:
        return PlannerDecision(
            next_layer=current_layer,
            follow_up_mode="NORMAL",
            anchor_detail="",
            hypothesis_status="EVADED" if consecutive_evasions >= 2 else "RESOLVED",
            should_finish=True,
        )

    if has_pending_contradiction and current_layer != "D7_CROSS_SOURCE_CONFRONT":
        return PlannerDecision(
            next_layer="D7_CROSS_SOURCE_CONFRONT",
            follow_up_mode="CONFRONT",
            anchor_detail=confront_anchor,
            hypothesis_status="PROBING",
            should_finish=False,
        )

    # 空话敷衍：不跳过当前层，横向换招死磕；连续 2 次闪避锁死 EVADED 并推进下一层取证
    if answer_verdict in {"EVASIVE", "EMPTY"}:
        if consecutive_evasions < 2:
            return PlannerDecision(
                next_layer=current_layer,
                follow_up_mode="ANTI_EVASION",
                anchor_detail=confront_anchor,
                hypothesis_status="PROBING",
                should_finish=False,
            )
        next_idx = min(layer_idx + 1, len(LAYER_ORDER) - 1)
        next_layer = LAYER_ORDER[next_idx]
        detail = DEFAULT_BAIT_STATEMENT if next_layer == "D6_PRINCIPLE_BAIT" else confront_anchor
        return PlannerDecision(
            next_layer=next_layer,
            follow_up_mode="BAIT" if next_layer == "D6_PRINCIPLE_BAIT" else "CONFRONT" if next_layer == "D7_CROSS_SOURCE_CONFRONT" else "NORMAL",
            anchor_detail=detail,
            hypothesis_status="EVADED",
            should_finish=False,
        )

    # 扎实回答平滑晋级下一层
    if layer_idx + 1 >= len(LAYER_ORDER):
        return PlannerDecision(
            next_layer=current_layer,
            follow_up_mode="NORMAL",
            anchor_detail="",
            hypothesis_status="RESOLVED",
            should_finish=True,
        )

    next_layer = LAYER_ORDER[layer_idx + 1]
    detail = DEFAULT_BAIT_STATEMENT if next_layer == "D6_PRINCIPLE_BAIT" else confront_anchor
    mode = "BAIT" if next_layer == "D6_PRINCIPLE_BAIT" else "CONFRONT" if next_layer == "D7_CROSS_SOURCE_CONFRONT" else "NORMAL"
    return PlannerDecision(
        next_layer=next_layer,
        follow_up_mode=mode,
        anchor_detail=detail,
        hypothesis_status="RESOLVED",
        should_finish=False,
    )
