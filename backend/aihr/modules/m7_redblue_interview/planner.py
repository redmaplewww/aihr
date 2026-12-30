# TRACE: M7-FN-02 / M7-FN-03 / M7-DES-02 / M7-DES-03 / M7-IMPL-02 / M7-IMPL-03 -> docs/modules/M7-redblue-interview/functional.md
"""M7 自由侦探式规划器：全量简历与 M6 源码底案、咬尾深追、独立 F4 探索与随境八股护栏。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aihr.kernel.envelopes import (
    ExamAssessmentEnvelope,
    ForensicLedgerEnvelope,
    OriginalityTier,
    ParsedResumeEnvelope,
)

from .playbooks import FIVE_PORTRAIT_FACETS

FACET_IDS: tuple[str, ...] = tuple(f["facet_id"] for f in FIVE_PORTRAIT_FACETS)
FACET_LABEL_MAP: dict[str, str] = {f["facet_id"]: f["short_label"] for f in FIVE_PORTRAIT_FACETS}


def assemble_four_source_ammo(
    forensic: ForensicLedgerEnvelope | None,
    exam: ExamAssessmentEnvelope | None,
    *,
    parsed: ParsedResumeEnvelope | None = None,
    topic_fallback: str = "AI Agent 工具编排系统",
) -> dict[str, Any]:
    """装配千人千面全量底案：脱敏简历原文 + M3/M9 证据 + M6 源码/问答 + 笔试行为摘要。"""
    anchors: list[dict[str, str]] = []
    primary_topic = topic_fallback
    persona_archetype = "GENERAL_CANDIDATE"
    # 严守 BND-002：仅允许读取脱敏盲评视图 blind_eval_view，严禁触碰 identity_vault
    resume_excerpt = ""
    if parsed is not None and parsed.blind_eval_view is not None:
        resume_excerpt = str(parsed.blind_eval_view.redacted_text or "").strip()[:2400]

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
        bg_align = forensic.mandatory_five_reviews.get("_background_project_alignment")
        if isinstance(bg_align, dict):
            bg_verdict = str(bg_align.get("overall_verdict") or "").upper()
            if bg_verdict in {"OVERSTATED_SCOPE", "CONTEXT_MISMATCH", "TIMELINE_CONFLICT"}:
                if persona_archetype == "GENERAL_CANDIDATE":
                    persona_archetype = "TEMPLATE_HIGH_CLAIM"
                bg_detail = str(
                    bg_align.get("reasoning")
                    or bg_align.get("career_stage_vs_role")
                    or bg_align.get("business_soil_vs_tech_metrics")
                    or ""
                ).strip()
                if bg_detail:
                    anchors.append(
                        {
                            "anchor_id": "M3_BG_ALIGN",
                            "source": "M3 背景对应",
                            "label": f"背景×项目自洽疑点（{bg_verdict}）",
                            "detail": bg_detail[:220],
                        }
                    )
        for idx, audit in enumerate(forensic.repo_audits, start=1):
            if audit.oss_upstream_diff is not None:
                contrib_note = (
                    f"；LLM净贡献裁定：{audit.oss_upstream_diff.llm_contribution_assessment[:110]}"
                    if audit.oss_upstream_diff.llm_contribution_assessment
                    else ""
                )
                anchors.append(
                    {
                        "anchor_id": f"M3_DIFF_{idx}",
                        "source": "M3 开源 Diff",
                        "label": f"上游对比 {audit.oss_upstream_diff.upstream_repo}",
                        "detail": f"净改动文件 {audit.oss_upstream_diff.net_changed_files} 个；{audit.oss_upstream_diff.diff_summary[:140]}{contrib_note}",
                    }
                )
            gf = audit.git_forensics or {}
            if gf.get("bulk_dump_suspected") or gf.get("multi_author_upstream_trace"):
                git_tag = "单次大体积突击提交" if gf.get("bulk_dump_suspected") else "含大量外部上游作者提交历史"
                anchors.append(
                    {
                        "anchor_id": f"M3_GIT_{idx}",
                        "source": "M3 Git 演进",
                        "label": f"Git 演进异常（{git_tag}）",
                        "detail": (
                            f"总提交 {gf.get('commit_count', 0)} 次，活跃 {gf.get('active_days', 0)} 天，"
                            f"时间跨度 {gf.get('span_days', 0)} 天（{gf.get('first_commit_date', '')}~{gf.get('last_commit_date', '')}）"
                        ),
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
    exam_code_excerpt: dict[str, str] = {}
    exam_qa_excerpt: dict[str, str] = {}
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

        raw_code_summary = bd.get("submitted_code_summary")
        if isinstance(raw_code_summary, dict):
            exam_code_excerpt = {str(k): str(v)[:1600] for k, v in list(raw_code_summary.items())[:6]}
        raw_qa_summary = bd.get("submitted_qa_summary")
        if isinstance(raw_qa_summary, dict):
            exam_qa_excerpt = {str(k): str(v)[:600] for k, v in list(raw_qa_summary.items())[:5]}

        raw_probes = bd.get("code_probe_targets") or []
        if isinstance(raw_probes, list):
            for idx, probe in enumerate(raw_probes[:2], start=1):
                p_text = str(probe or "").strip()
                if p_text:
                    anchors.append(
                        {
                            "anchor_id": f"M6_CODE_{idx}",
                            "source": "M6 源码复核",
                            "label": "笔试源码关键追问点",
                            "detail": p_text,
                        }
                    )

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
        if forensic is not None and float(exam.part1_code_score) < 48.0:
            high_claim = any(
                a.originality_tier in {OriginalityTier.ORIGINAL_FULL_PROJECT, OriginalityTier.OSS_SUBSTANTIVE_CONTRIBUTION}
                for a in forensic.repo_audits
            ) or str((forensic.mandatory_five_reviews.get("_background_project_alignment") or {}).get("overall_verdict") or "") in {
                "OVERSTATED_SCOPE",
                "CONTEXT_MISMATCH",
            }
            if high_claim:
                anchors.append(
                    {
                        "anchor_id": "M6_CODE_GAP",
                        "source": "M6 跨关代码反差",
                        "label": "简历高阶架构主张 vs 笔试实战代码反差",
                        "detail": f"简历声称主导复杂 Agent 架构，但 45 分钟开放工具实战项目仅获 {exam.part1_code_score}/70（黑盒 {exam.blackbox_score}/45）",
                    }
                )

    sources = {a["source"] for a in anchors}
    if resume_excerpt:
        sources.add("M2 脱敏简历")
    if exam_code_excerpt:
        sources.add("M6 源码快照")

    return {
        "primary_topic": primary_topic,
        "persona_archetype": persona_archetype,
        "resume_excerpt": resume_excerpt,
        "exam_behavior_summary": exam_summary,
        "exam_code_excerpt": exam_code_excerpt,
        "exam_qa_excerpt": exam_qa_excerpt,
        "anchors": anchors,
        "source_count": len(sources),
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
    follow_up_mode: str  # NORMAL | ANTI_EVASION | DRILL_DOWN | BAIT | CONFRONT


def plan_next_freeflow_move(
    *,
    facet_ledger: dict[str, dict[str, Any]],
    ammo: dict[str, Any],
    turns: list[dict[str, Any]],
    consecutive_evasions: int,
    last_verdict: str,
    last_intent: str = "",
    max_turns: int = 10,
) -> FreeflowPlan:
    """柔性自由追击规划器：咬尾深追 + 独立 F4 探索 + 贴身辨伪 + 随境八股克制门禁 + 五维饱和收官。"""
    turn_count = len(turns)
    min_clarity = min(float(v.get("clarity", 0.0)) for v in facet_ledger.values())
    all_high_clarity = all(float(v.get("clarity", 0.0)) >= 0.75 for v in facet_ledger.values())
    all_facets_touched = all(int(v.get("turns_touched", 0)) >= 1 for v in facet_ledger.values())

    intent_counts: dict[str, int] = {}
    for t in turns:
        tag = str(t.get("intent_tag") or "")
        if tag:
            intent_counts[tag] = intent_counts.get(tag, 0) + 1

    bait_used = intent_counts.get("架构定力辨伪", 0) >= 1
    fundamentals_count = intent_counts.get("随境原理八股", 0)
    confront_count = intent_counts.get("证据施压与拷打", 0)
    f3_asked = intent_counts.get("开发与AI习惯侧写", 0) >= 1
    f4_asked = intent_counts.get("自学与内驱探索", 0) >= 1
    f5_asked = intent_counts.get("性格与归因观察", 0) >= 1
    required_intents_covered = f3_asked and f4_asked and f5_asked
    effective_last_intent = last_intent or (str(turns[-1].get("intent_tag") or "") if turns else "")
    prev_two_same = (
        len(turns) >= 2
        and str(turns[-1].get("intent_tag") or "") == str(turns[-2].get("intent_tag") or "")
        and bool(str(turns[-1].get("intent_tag") or ""))
    )

    should_finish = False
    if turn_count >= max_turns:
        should_finish = True
    elif turn_count >= 7 and min_clarity >= 0.65 and bait_used and all_facets_touched and required_intents_covered and consecutive_evasions == 0:
        should_finish = True
    elif turn_count >= 6 and all_high_clarity and bait_used and all_facets_touched and required_intents_covered:
        should_finish = True

    sorted_facets = sorted(
        FACET_IDS,
        key=lambda fid: (
            int(facet_ledger.get(fid, {}).get("turns_touched", 0)) >= 1,
            float(facet_ledger.get(fid, {}).get("clarity", 0.0)),
            int(facet_ledger.get(fid, {}).get("turns_touched", 0)),
        ),
    )
    blurry = sorted_facets[:3]

    used_anchor_ids = {str(t.get("used_anchor_id") or "") for t in turns if t.get("used_anchor_id")}
    unprobed_anchors = [a for a in (ammo.get("anchors") or []) if a.get("anchor_id") not in used_anchor_ids]

    allow_fundamental = fundamentals_count < 2 and effective_last_intent != "随境原理八股" and turn_count >= 1
    selected_anchor = unprobed_anchors[0] if unprobed_anchors else None
    follow_up_mode = "NORMAL"

    # 强制保底覆盖：禁止 CONFRONT/FLAW_EXPOSED 连续霸屏饿死 BAIT、随境八股与 F3/F4/F5 独立切面
    can_confront = confront_count < 4 and not (prev_two_same and effective_last_intent == "证据施压与拷打")

    if not bait_used and turn_count >= 4:
        suggested_intent = "架构定力辨伪"
        follow_up_mode = "BAIT"
        selected_anchor = {
            "anchor_id": "FLAWED_PROPOSAL",
            "source": "设计定力测试",
            "label": "贴身糟糕快捷提议",
            "detail": (
                "请基于候选人刚才聊到的具体项目或 M6 提交源码，现场构造一个看似省代码/提效、"
                "实则违背确定性护栏/幂等防重/安全边界的快捷提议，严禁照抄固定模板"
            ),
        }
    elif turn_count >= 5 and not required_intents_covered:
        # 后半程优先补齐尚未显式提问的独立切面（F3 开发/AI习惯、F4 自学与内驱、F5 性格归因）
        if not f3_asked:
            suggested_intent = "开发与AI习惯侧写"
        elif not f4_asked:
            suggested_intent = "自学与内驱探索"
        else:
            suggested_intent = "性格与归因观察"
    elif last_verdict in {"EVASIVE", "EMPTY"} and consecutive_evasions < 2 and can_confront:
        suggested_intent = "证据施压与拷打" if selected_anchor else (effective_last_intent or "设计取舍深挖")
        follow_up_mode = "ANTI_EVASION"
    elif last_verdict == "FLAW_EXPOSED" and selected_anchor and can_confront:
        suggested_intent = "证据施压与拷打"
        follow_up_mode = "CONFRONT"
    elif (
        last_verdict == "PARTIAL"
        and turn_count >= 1
        and effective_last_intent
        and effective_last_intent not in {"随境原理八股", "架构定力辨伪", "自学与内驱探索"}
        and not prev_two_same
        and turn_count < max_turns - 3
    ):
        suggested_intent = effective_last_intent
        follow_up_mode = "DRILL_DOWN"
    elif unprobed_anchors and turn_count in {2} and can_confront:
        suggested_intent = "证据施压与拷打"
        follow_up_mode = "CONFRONT"
    elif allow_fundamental and turn_count in {1, 3} and fundamentals_count < 1:
        suggested_intent = "随境原理八股"
    elif not f3_asked and effective_last_intent != "开发与AI习惯侧写":
        suggested_intent = "开发与AI习惯侧写"
    elif not f4_asked and effective_last_intent != "自学与内驱探索":
        suggested_intent = "自学与内驱探索"
    elif not f5_asked and effective_last_intent != "性格与归因观察":
        suggested_intent = "性格与归因观察"
    elif blurry:
        top_blur = blurry[0]
        if top_blur == "F4_LEARNING_AND_CURIOSITY" and effective_last_intent != "自学与内驱探索":
            suggested_intent = "自学与内驱探索"
        elif top_blur == "F3_DEV_AND_AI_HABITS" and effective_last_intent != "开发与AI习惯侧写":
            suggested_intent = "开发与AI习惯侧写"
        elif top_blur == "F5_PERSONALITY_AND_COLLAB" and effective_last_intent != "性格与归因观察":
            suggested_intent = "性格与归因观察"
        elif top_blur == "F2_AUTHENTICITY_AND_HONESTY" and selected_anchor and can_confront:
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
