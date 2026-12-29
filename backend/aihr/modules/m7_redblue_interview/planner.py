# TRACE: M7-FN-02 / M7-FN-03 / M7-DES-02 / M7-DES-03 / M7-IMPL-02 / M7-IMPL-03 -> docs/modules/M7-redblue-interview/functional.md
"""M7 自由侦探式规划器：五维清晰度账本、随境八股克制护栏与四源专属底案装配。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aihr.kernel.envelopes import ExamAssessmentEnvelope, ForensicLedgerEnvelope, OriginalityTier

from .playbooks import DEFAULT_FLAWED_PROPOSAL, FIVE_PORTRAIT_FACETS

FACET_IDS: tuple[str, ...] = tuple(f["facet_id"] for f in FIVE_PORTRAIT_FACETS)
FACET_LABEL_MAP: dict[str, str] = {f["facet_id"]: f["short_label"] for f in FIVE_PORTRAIT_FACETS}


def assemble_four_source_ammo(
    forensic: ForensicLedgerEnvelope | None,
    exam: ExamAssessmentEnvelope | None,
    *,
    topic_fallback: str = "AI Agent 工具编排系统",
) -> dict[str, Any]:
    """装配千人千面专属底案：画像原型 + 四源可查锚点 + 笔试行为摘要。"""
    anchors: list[dict[str, str]] = []
    primary_topic = topic_fallback
    persona_archetype = "GENERAL_CANDIDATE"

    if forensic is not None:
        proj = str(forensic.mandatory_five_reviews.get("_primary_project_title") or "").strip()
        if proj:
            primary_topic = proj

        tiers = {a.originality_tier for a in forensic.repo_audits}
        kb_verdict = str(forensic.kb_similarity_and_benchmark.get("verdict") or "")
        if OriginalityTier.OSS_COSMETIC_FORK in tiers:
            persona_archetype = "OSS_FORK_SUSPECT"
        elif kb_verdict == "TEMPLATE_COPY":
            persona_archetype = "TEMPLATE_HIGH_CLAIM"
        elif OriginalityTier.ORIGINAL_PERSONAL_TOY in tiers or OriginalityTier.ORIGINAL_FULL_PROJECT in tiers:
            persona_archetype = "ORIGINAL_BUILDER"
        elif OriginalityTier.NO_PUBLIC_REPO in tiers:
            persona_archetype = "PRIVATE_REPO_PRACTITIONER"

        for idx, h in enumerate(forensic.initial_hypotheses[:3], start=1):
            anchors.append(
                {
                    "anchor_id": f"M3_HYP_{idx}",
                    "source": "M3 简历疑点",
                    "label": f"疑点（{h.get('topic', '项目细节')}）",
                    "detail": str(h.get("suspicion") or h.get("claim") or ""),
                }
            )
        if kb_verdict == "TEMPLATE_COPY":
            anchors.append(
                {
                    "anchor_id": "M9_TEMPLATE",
                    "source": "M9 模板对照",
                    "label": "相似开源/培训班骨架",
                    "detail": "知识库召回了高度相似的常见骨架，需核清本人真实改写边界与评估口径",
                }
            )
        for idx, audit in enumerate(forensic.repo_audits, start=1):
            if audit.oss_upstream_diff is not None:
                anchors.append(
                    {
                        "anchor_id": f"M3_DIFF_{idx}",
                        "source": "M3 开源 Diff",
                        "label": f"上游对比 {audit.oss_upstream_diff.upstream_repo}",
                        "detail": f"净改动文件 {audit.oss_upstream_diff.net_changed_files} 个；{audit.oss_upstream_diff.diff_summary[:180]}",
                    }
                )
            if audit.docker_blind_ux_report is not None and audit.docker_blind_ux_report.found_bugs:
                anchors.append(
                    {
                        "anchor_id": f"M3_UX_{idx}",
                        "source": "M3 盲盒实测",
                        "label": "真实黑盒用户踩到的 Bug",
                        "detail": "；".join(audit.docker_blind_ux_report.found_bugs[:3]),
                    }
                )

    exam_summary = ""
    if exam is not None:
        bd = dict(exam.part1_test_breakdown or {})
        failed = [str(c.get("case_id", "")) for c in (bd.get("cases") or []) if not c.get("passed")]
        tel = dict(exam.basic_telemetry or {})
        parts = [
            f"总分 {exam.exam_total_score}/100（迷你 Agent 项目 {exam.part1_code_score}/70"
            f"［黑盒 {exam.blackbox_score}/45 + 架构 {exam.arch_review_score}/25］"
            f" + 场景问答 {exam.part2_design_score}/30）"
        ]
        if failed:
            parts.append(f"未过单测：{','.join(failed)}")
        if tel.get("blur_count"):
            parts.append(f"笔试切屏 {tel['blur_count']} 次")
        if tel.get("smoke_runs"):
            parts.append(f"自测运行 {tel['smoke_runs']} 次")
        exam_summary = "；".join(parts)

        if exam.design_notes:
            anchors.append(
                {
                    "anchor_id": "M6_NOTES",
                    "source": "M6 笔试表现",
                    "label": f"{exam.duration_minutes} 分钟实战笔试设计笔记",
                    "detail": f"{exam_summary}；笔记：{'；'.join(exam.design_notes[:3])}",
                }
            )
        elif failed:
            anchors.append(
                {
                    "anchor_id": "M6_FAIL",
                    "source": "M6 笔试表现",
                    "label": "笔试未通过边界用例",
                    "detail": exam_summary,
                }
            )

    return {
        "primary_topic": primary_topic,
        "persona_archetype": persona_archetype,
        "exam_behavior_summary": exam_summary,
        "anchors": anchors,
        "source_count": len({a["source"] for a in anchors}),
    }


def init_facet_ledger(base_cap: float = 70.0, base_auth: float = 75.0) -> dict[str, dict[str, Any]]:
    """初始化五维人物侧写清晰度账本（0.0 表示尚未聊透，>=0.65 表示已有扎实证据）。"""
    cap_seed = max(35.0, min(80.0, round(float(base_cap) * 0.85, 1)))
    auth_seed = max(35.0, min(80.0, round(float(base_auth) * 0.85, 1)))
    return {
        "F1_DESIGN_AND_FUNDAMENTALS": {"score": cap_seed, "clarity": 0.0, "turns_touched": 0, "observations": []},
        "F2_AUTHENTICITY_AND_HONESTY": {"score": auth_seed, "clarity": 0.0, "turns_touched": 0, "observations": []},
        "F3_DEV_AND_AI_HABITS": {"score": 55.0, "clarity": 0.0, "turns_touched": 0, "observations": []},
        "F4_LEARNING_AND_CURIOSITY": {"score": 55.0, "clarity": 0.0, "turns_touched": 0, "observations": []},
        "F5_PERSONALITY_AND_COLLAB": {"score": 55.0, "clarity": 0.0, "turns_touched": 0, "observations": []},
    }


@dataclass(frozen=True)
class FreeflowPlan:
    blurry_facets: list[str]
    suggested_intent: str
    allow_contextual_fundamental: bool
    unprobed_anchors: list[dict[str, str]]
    selected_anchor: dict[str, str] | None
    should_finish: bool
    follow_up_mode: str  # NORMAL | ANTI_EVASION | BAIT | CONFRONT


def plan_next_freeflow_move(
    *,
    facet_ledger: dict[str, dict[str, Any]],
    ammo: dict[str, Any],
    turns: list[dict[str, Any]],
    consecutive_evasions: int,
    last_verdict: str,
    max_turns: int = 10,
) -> FreeflowPlan:
    """柔性自由追击规划器：不锁提问顺序，仅提供盲区提示、八股克制门禁与自主收官判断。"""
    turn_count = len(turns)
    min_clarity = min(float(v.get("clarity", 0.0)) for v in facet_ledger.values())
    all_high_clarity = all(float(v.get("clarity", 0.0)) >= 0.75 for v in facet_ledger.values())

    intent_counts: dict[str, int] = {}
    for t in turns:
        tag = str(t.get("intent_tag") or "")
        if tag:
            intent_counts[tag] = intent_counts.get(tag, 0) + 1

    fundamentals_count = intent_counts.get("随境原理八股", 0)
    last_intent = str(turns[-1].get("intent_tag") or "") if turns else ""
    allow_fundamental = fundamentals_count < 2 and last_intent != "随境原理八股" and turn_count >= 1
    bait_used = intent_counts.get("架构定力辨伪", 0) >= 1

    should_finish = False
    if turn_count >= max_turns:
        should_finish = True
    elif turn_count >= 7 and min_clarity >= 0.65 and consecutive_evasions == 0 and (bait_used or turn_count >= 8):
        should_finish = True
    elif turn_count >= 6 and all_high_clarity and consecutive_evasions == 0 and (bait_used or turn_count >= 8):
        should_finish = True

    sorted_facets = sorted(
        FACET_IDS,
        key=lambda fid: (float(facet_ledger.get(fid, {}).get("clarity", 0.0)), int(facet_ledger.get(fid, {}).get("turns_touched", 0))),
    )
    blurry = sorted_facets[:3]

    used_anchor_ids = {str(t.get("used_anchor_id") or "") for t in turns if t.get("used_anchor_id")}
    unprobed_anchors = [a for a in (ammo.get("anchors") or []) if a.get("anchor_id") not in used_anchor_ids]

    selected_anchor = unprobed_anchors[0] if unprobed_anchors else None
    follow_up_mode = "NORMAL"

    if last_verdict in {"EVASIVE", "EMPTY"} and consecutive_evasions < 2:
        suggested_intent = "证据施压与拷打" if selected_anchor else "设计取舍深挖"
        follow_up_mode = "ANTI_EVASION"
    elif last_verdict == "FLAW_EXPOSED" and selected_anchor:
        suggested_intent = "证据施压与拷打"
        follow_up_mode = "CONFRONT"
    elif not bait_used and turn_count >= 5:
        suggested_intent = "架构定力辨伪"
        follow_up_mode = "BAIT"
        selected_anchor = {"anchor_id": "FLAWED_PROPOSAL", "source": "设计定力测试", "label": "糟糕快捷提议", "detail": DEFAULT_FLAWED_PROPOSAL}
    elif unprobed_anchors and turn_count in {2, 4} and intent_counts.get("证据施压与拷打", 0) < 2:
        suggested_intent = "证据施压与拷打"
        follow_up_mode = "CONFRONT"
    elif allow_fundamental and turn_count in {1, 3} and fundamentals_count < 1:
        suggested_intent = "随境原理八股"
    elif blurry:
        top_blur = blurry[0]
        if top_blur == "F3_DEV_AND_AI_HABITS":
            suggested_intent = "开发与AI习惯侧写"
        elif top_blur in {"F5_PERSONALITY_AND_COLLAB", "F4_LEARNING_AND_CURIOSITY"}:
            suggested_intent = "性格与归因观察"
        elif top_blur == "F2_AUTHENTICITY_AND_HONESTY" and selected_anchor:
            suggested_intent = "证据施压与拷打"
            follow_up_mode = "CONFRONT"
        else:
            suggested_intent = "设计取舍深挖"
    else:
        suggested_intent = "设计取舍深挖"

    return FreeflowPlan(
        blurry_facets=blurry,
        suggested_intent=suggested_intent,
        allow_contextual_fundamental=allow_fundamental,
        unprobed_anchors=unprobed_anchors,
        selected_anchor=selected_anchor,
        should_finish=should_finish,
        follow_up_mode=follow_up_mode,
    )
