# TRACE: M8-FN-01 / M8-FN-02 / M8-DES-01 / M8-DES-02 / M8-IMPL-01 / M8-IMPL-02 -> docs/modules/M8-executive-dossier/functional.md
"""M8 七路信封纯只读合成器：挤压水分、跨三关对质表、Top-3 决定性切片与终面追问弹药。"""

from __future__ import annotations

import uuid
from typing import Any

from aihr.kernel.envelopes import (
    AiUsageProfile,
    ExamAssessmentEnvelope,
    ExecutiveDossierEnvelope,
    FocusViolationLevel,
    ForensicLedgerEnvelope,
    InterviewAssessmentEnvelope,
    OriginalityTier,
    ParsedResumeEnvelope,
    ScoringRouteEnvelope,
    VerdictTier,
)


def synthesize_dossier(
    *,
    candidate_id: str,
    job_slug: str,
    parsed: ParsedResumeEnvelope | None,
    forensic: ForensicLedgerEnvelope | None,
    scoring: ScoringRouteEnvelope | None,
    exam: ExamAssessmentEnvelope | None,
    interview: InterviewAssessmentEnvelope | None,
) -> ExecutiveDossierEnvelope:
    claimed = float(scoring.total_balanced_score) if scoring is not None else 0.0
    if interview is not None:
        verified_cap = float(interview.verified_capability_score)
        auth_conf = float(interview.verified_authenticity_confidence)
        focus_level = interview.focus_violation_level
    elif exam is not None:
        verified_cap = float(exam.exam_total_score)
        auth_conf = float(scoring.authenticity_confidence) if scoring is not None else 60.0
        focus_level = FocusViolationLevel.CLEAN
    else:
        verified_cap = float(scoring.capability_score) if scoring is not None else 0.0
        auth_conf = float(scoring.authenticity_confidence) if scoring is not None else 0.0
        focus_level = FocusViolationLevel.CLEAN

    water_delta = round(claimed - verified_cap, 2)

    # 汇总 M3 产品体验分与开源原创度结论
    ux_parts: list[str] = []
    orig_parts: list[str] = []
    if forensic is not None:
        for a in forensic.repo_audits:
            if a.originality_tier == OriginalityTier.ORIGINAL_PERSONAL_TOY:
                orig_parts.append("个人真实 Toy 自研（已提权）")
            elif a.originality_tier == OriginalityTier.ORIGINAL_FULL_PROJECT:
                orig_parts.append("完整原创自研项目（已提权）")
            elif a.originality_tier == OriginalityTier.OSS_COSMETIC_FORK:
                net = a.oss_upstream_diff.net_changed_files if a.oss_upstream_diff else 0
                orig_parts.append(f"开源库套壳/轻改（净改动 {net} 文件，已降权）")
            elif a.originality_tier == OriginalityTier.OSS_SUBSTANTIVE_CONTRIBUTION:
                orig_parts.append("开源库实质性净贡献")
            elif a.originality_tier == OriginalityTier.NO_PUBLIC_REPO:
                orig_parts.append("无公开代码仓（未按 0 分拉低）")
            if a.docker_blind_ux_report is not None:
                ux = a.docker_blind_ux_report
                if ux.boot_status == "BOOTED":
                    avg_ux = round((ux.journey_score + ux.logic_score + ux.ux_score + ux.error_recovery_score + ux.completeness_score) / 5.0, 1)
                    ux_parts.append(f"盲盒用户均分 {avg_ux}（发现问题 {len(ux.found_bugs)} 项）")
                else:
                    ux_parts.append(f"盲盒容器状态：{ux.boot_status}")

    ux_summary = "；".join(dict.fromkeys(ux_parts)) or "尚未执行 Docker 盲盒实测"
    orig_summary = "；".join(dict.fromkeys(orig_parts)) or "暂无代码仓取证信息"

    # 五档终审定性与 AI 使用画像
    flags = set(interview.flags) if interview is not None else set()
    hard_rejected = bool(scoring and scoring.hard_gate_hits)
    if hard_rejected or auth_conf < 40.0 or ("BAIT_SWALLOWED" in flags and focus_level == FocusViolationLevel.CRITICAL):
        verdict = VerdictTier.REJECT_FABRICATION
        profile = AiUsageProfile.HIGH_RISK_FAB_OR_COPILOT
    elif verified_cap >= 75.0 and auth_conf >= 70.0 and water_delta < 12.0:
        verdict = VerdictTier.STRONG_RECOMMEND
        profile = AiUsageProfile.GENUINE_AI_DRIVER
    elif verified_cap >= 60.0 and water_delta >= 12.0:
        verdict = VerdictTier.RECOMMEND_DOWNGRADED
        profile = AiUsageProfile.PACKAGED_TEMPLATE_JUNIOR
    elif verified_cap < 55.0 and interview is not None:
        verdict = VerdictTier.REJECT_CAPABILITY
        profile = AiUsageProfile.PACKAGED_TEMPLATE_JUNIOR
    else:
        verdict = VerdictTier.GRAY_HUMAN_REVIEW
        profile = AiUsageProfile.PACKAGED_TEMPLATE_JUNIOR

    # 跨三关主张对质矩阵
    matrix: list[dict[str, Any]] = []
    if forensic is not None:
        for h in forensic.initial_hypotheses[:3]:
            topic = str(h.get("topic", "项目核验"))
            exam_note = exam.design_notes[0] if (exam and exam.design_notes) else "未参加或暂无笔试笔记"
            itv_note = "未进入 AI 面试"
            if interview and interview.resolved_hypotheses:
                itv_note = f"{interview.resolved_hypotheses[0].get('status', 'PROBING')}：{interview.resolved_hypotheses[0].get('note', '')}"
            matrix.append(
                {
                    "topic": topic,
                    "m3_claim": str(h.get("claim") or h.get("suspicion") or ""),
                    "m6_evidence": exam_note,
                    "m7_conclusion": itv_note,
                }
            )
    if not matrix:
        matrix.append(
            {
                "topic": "综合履历与实测闭环",
                "m3_claim": orig_summary,
                "m6_evidence": f"笔试总分 {exam.exam_total_score}/100" if exam else "未参加笔试",
                "m7_conclusion": f"核验能力 {verified_cap} / 真实度 {auth_conf}" if interview else "未进入面试",
            }
        )

    # Top-3 决定性切片（按判别权重排序）
    candidates_moments: list[tuple[int, dict[str, Any]]] = []
    if hard_rejected and scoring is not None:
        candidates_moments.append((100, {"stage": "M4", "title": "命中确定性硬淘汰", "detail": "、".join(scoring.hard_gate_hits)}))
    if focus_level != FocusViolationLevel.CLEAN:
        candidates_moments.append((95, {"stage": "M7", "title": f"防作弊等级：{focus_level.value}", "detail": f"共触发 {len(interview.anti_cheat_events) if interview else 0} 条护栏事件"}))
    if "BAIT_SWALLOWED" in flags:
        candidates_moments.append((90, {"stage": "M7", "title": "合理谬误辨伪未通过", "detail": "顺从了无限重试参数错误的错误建议"}))
    elif "BAIT_DEFEATED" in flags:
        candidates_moments.append((85, {"stage": "M7", "title": "成功识破工程谬误", "detail": "冷静指出无限重试与预算边界风险"}))
    if water_delta >= 12.0:
        candidates_moments.append((80, {"stage": "M8", "title": "挤水分落差显著", "detail": f"初筛均衡分 {claimed} vs 实测核验分 {verified_cap}（落差 {water_delta}）"}))
    if exam is not None:
        candidates_moments.append((70, {"stage": "M6", "title": "18 分钟实战笔试结果", "detail": f"代码 {exam.part1_code_score}/60 + 短设计 {exam.part2_design_score}/40，passed={exam.passed}"}))
    if parsed is not None and parsed.tampering_signals:
        candidates_moments.append((88, {"stage": "M2", "title": "简历隐藏层异常信号", "detail": f"共检出 {len(parsed.tampering_signals)} 条异常"}))
    decisive_moments = [m for _, m in sorted(candidates_moments, key=lambda x: x[0], reverse=True)[:3]]

    # 终面追问弹药（2~3 条）
    ammo: list[str] = []
    if water_delta >= 10:
        ammo.append(f"针对初筛分（{claimed}）与实测核验分（{verified_cap}）的 {water_delta} 分落差，现场请候选人复盘最薄弱的一处边界设计。")
    if focus_level != FocusViolationLevel.CLEAN:
        ammo.append(f"面试期间触发 {focus_level.value} 切屏/焦点提醒，终面建议现场共享代码编辑器走一遍改动思路。")
    if "原创" in orig_summary:
        ammo.append("请候选人展示其个人自研项目最满意的一次 Bug 排查提交记录与权衡过程。")
    if len(ammo) < 2:
        ammo.append("围绕笔试第 2 题提到的故障降级步骤，追问真实线上流量增大 10 倍时的改造优先级。")
    if len(ammo) < 2:
        ammo.append("请候选人现场给出最小验收集合的通过/回滚红线指标。")

    stages_done = [
        name
        for name, present in [
            ("M2", parsed is not None),
            ("M3", forensic is not None),
            ("M4", scoring is not None),
            ("M6", exam is not None),
            ("M7", interview is not None),
        ]
        if present
    ]
    missing_stages = [s for s in ("M2", "M3", "M4", "M6", "M7") if s not in stages_done]
    stage_note = f"已完成阶段：{', '.join(stages_done) or '无'}"
    if missing_stages:
        stage_note += f"（未考/待完成：{', '.join(missing_stages)}）"

    summary = (
        f"终审定性：{verdict.value}。初筛均衡分 {claimed} -> 实测核验分 {verified_cap}"
        f"（水分差 {water_delta}），真实性置信度 {auth_conf}。{stage_note}。"
    )

    return ExecutiveDossierEnvelope(
        dossier_id=f"dos_{uuid.uuid4().hex[:10]}",
        candidate_id=candidate_id,
        job_slug=job_slug,
        verdict_tier=verdict,
        claimed_balanced_score=claimed,
        verified_capability_score=verified_cap,
        water_squeezed_delta=water_delta,
        authenticity_confidence=auth_conf,
        product_ux_summary=ux_summary,
        oss_originality_summary=orig_summary,
        focus_violation_level=focus_level,
        ai_usage_profile=profile,
        claim_reality_matrix=matrix,
        decisive_moments=decisive_moments,
        final_round_ammo=ammo[:3],
        summary=summary,
    )
