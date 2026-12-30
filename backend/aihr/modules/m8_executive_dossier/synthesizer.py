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


# TRACE: M8-FN-02 / M8-DES-02 — evidence must be linked, not inferred by position.
def _turn_evidence(turn: dict[str, Any]) -> str:
    turn_no = turn.get("turn")
    parts = [f"第{turn_no}轮" if turn_no is not None else "轮次未记录"]
    for key, label in (("question", "题面"), ("answer", "回答"), ("note", "评估")):
        value = str(turn.get(key) or "").strip()
        if value:
            # Keep the report concise; the full original turn remains in M7.
            excerpt = value[:180] + ("…" if len(value) > 180 else "")
            parts.append(f"{label}：{excerpt}")
    if len(parts) == 1:
        parts.append("暂无题面、回答或评估详情")
    return "；".join(parts)


def _hypothesis_conclusion(interview: InterviewAssessmentEnvelope | None, hypothesis_index: int) -> str:
    if interview is None:
        return "未进入 AI 面试"
    # M7's planner assigns M3_HYP_<1-based ordinal> in the forensic ledger.
    anchor = f"M3_HYP_{hypothesis_index}"
    matched = [t for t in interview.turns if t.get("used_anchor_id") == anchor]
    if not matched:
        return "未找到与此疑点关联的面试轮次"
    conclusions = []
    for turn in matched:
        status = {"EVASIVE": "EVADED", "SUBSTANTIVE": "RESOLVED"}.get(str(turn.get("verdict") or ""), "PROBING")
        conclusions.append(f"{status}：{_turn_evidence(turn)}")
    return "；".join(conclusions)


def _bait_detail(interview: InterviewAssessmentEnvelope | None, outcome: str) -> str:
    matched = [t for t in (interview.turns if interview else []) if t.get("bait_outcome") == outcome]
    if not matched:
        return f"M7 已记录 {outcome} 标记，但暂无对应轮次的题面及回答证据"
    return "；".join(_turn_evidence(turn) for turn in matched)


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
            gf = a.git_forensics or {}
            git_note = ""
            if gf.get("has_git_history"):
                if gf.get("bulk_dump_suspected"):
                    git_note = f"［Git 仅 {gf.get('commit_count', 0)} 次突击提交］"
                else:
                    git_note = f"［Git {gf.get('commit_count', 0)} 次提交 / 活跃 {gf.get('active_days', 0)} 天］"
            if a.originality_tier == OriginalityTier.ORIGINAL_PERSONAL_TOY:
                orig_parts.append(f"个人真实 Toy 自研（已提权）{git_note}")
            elif a.originality_tier == OriginalityTier.ORIGINAL_FULL_PROJECT:
                orig_parts.append(f"完整原创自研项目（已提权）{git_note}")
            elif a.originality_tier == OriginalityTier.OSS_COSMETIC_FORK:
                net = a.oss_upstream_diff.net_changed_files if a.oss_upstream_diff else 0
                orig_parts.append(f"开源库套壳/轻改（净改动 {net} 文件，已降权）{git_note}")
            elif a.originality_tier == OriginalityTier.OSS_SUBSTANTIVE_CONTRIBUTION:
                orig_parts.append(f"开源库实质性净贡献{git_note}")
            elif a.originality_tier == OriginalityTier.NO_PUBLIC_REPO:
                orig_parts.append("无公开代码仓（未按 0 分拉低）")
            if a.docker_blind_ux_report is not None:
                ux = a.docker_blind_ux_report
                if ux.boot_status == "BOOTED":
                    avg_ux = round((ux.journey_score + ux.logic_score + ux.ux_score + ux.error_recovery_score + ux.completeness_score) / 5.0, 1)
                    ux_parts.append(f"盲盒用户均分 {avg_ux}（发现问题 {len(ux.found_bugs)} 项）")
                else:
                    ux_parts.append(f"盲盒容器状态：{ux.boot_status}")
        bg_align = forensic.mandatory_five_reviews.get("_background_project_alignment")
        if isinstance(bg_align, dict) and bg_align.get("overall_verdict"):
            bg_v = str(bg_align.get("overall_verdict"))
            orig_parts.append(f"背景对应：{bg_v}")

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
        for idx, h in enumerate(forensic.initial_hypotheses[:3], start=1):
            topic = str(h.get("topic", "项目核验"))
            # M6 design_notes are plain text without hypothesis anchors.
            exam_note = "已有笔试笔记，但未关联此疑点" if (exam and exam.design_notes) else "未参加或暂无笔试笔记"
            itv_note = _hypothesis_conclusion(interview, idx)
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
        candidates_moments.append((90, {"stage": "M7", "title": "合理谬误辨伪未通过", "detail": _bait_detail(interview, "BAIT_SWALLOWED")}))
    elif "BAIT_DEFEATED" in flags:
        candidates_moments.append((85, {"stage": "M7", "title": "成功识破工程谬误", "detail": _bait_detail(interview, "BAIT_DEFEATED")}))
    if water_delta >= 12.0:
        candidates_moments.append((80, {"stage": "M8", "title": "挤水分落差显著", "detail": f"初筛均衡分 {claimed} vs 实测核验分 {verified_cap}（落差 {water_delta}）"}))
    if interview is not None:
        contradictions = [str(c).strip() for c in ((interview.person_portrait or {}).get("contradictions") or []) if str(c).strip()]
        if contradictions:
            candidates_moments.append((92, {"stage": "M7", "title": "发现前后矛盾/夸大落差", "detail": "；".join(contradictions[:2])}))
    if exam is not None:
        candidates_moments.append((70, {"stage": "M6", "title": "45 分钟迷你 Agent 实战笔试", "detail": f"Agent项目 {exam.part1_code_score}/70（黑盒 {exam.blackbox_score}/45 + 架构 {exam.arch_review_score}/25）+ 场景问答 {exam.part2_design_score}/30，passed={exam.passed}"}))
    if parsed is not None and parsed.tampering_signals:
        candidates_moments.append((88, {"stage": "M2", "title": "简历隐藏层异常信号", "detail": f"共检出 {len(parsed.tampering_signals)} 条异常"}))
    decisive_moments = [m for _, m in sorted(candidates_moments, key=lambda x: x[0], reverse=True)[:3]]

    # 终面追问弹药（2~3 条）
    ammo: list[str] = []
    if water_delta >= 10:
        ammo.append(f"针对初筛分（{claimed}）与实测核验分（{verified_cap}）的 {water_delta} 分落差，现场请候选人复盘最薄弱的一处边界设计。")
    if interview is not None:
        contradictions = [str(c).strip() for c in ((interview.person_portrait or {}).get("contradictions") or []) if str(c).strip()]
        if contradictions:
            ammo.append(f"终面重点对质面试前后矛盾：{contradictions[0]}")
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
    if interview is not None and interview.person_portrait:
        p_sum = str(interview.person_portrait.get("overall_persona_summary") or "").strip()
        if p_sum:
            summary += f" 人物侧写：{p_sum}"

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


def _clamp100(val: float) -> float:
    return round(max(0.0, min(100.0, val)), 1)


def compute_meta_competencies(
    *,
    candidate_id: str,
    forensic: ForensicLedgerEnvelope | None,
    scoring: ScoringRouteEnvelope | None,
    exam: ExamAssessmentEnvelope | None,
    interview: InterviewAssessmentEnvelope | None,
) -> dict[str, Any]:
    # TRACE: M8-FN-01 / M8-FN-02 -> 抽象元能力行为证据聚合（自学能力 / AI 意识 / 工程边界）
    evidence_bullets: list[str] = []

    # 1. 自学与陌生迁移力（self_learning_agility）
    learn_score = 55.0
    if forensic is not None:
        tiers = {a.originality_tier for a in forensic.repo_audits}
        if OriginalityTier.ORIGINAL_PERSONAL_TOY in tiers:
            learn_score += 18.0
            evidence_bullets.append("自学证据：独立搭建个人自研小工具（Toy 项目提权）")
        elif OriginalityTier.ORIGINAL_FULL_PROJECT in tiers:
            learn_score += 20.0
            evidence_bullets.append("自学证据：具备完整原创工程项目闭环")
        elif OriginalityTier.OSS_SUBSTANTIVE_CONTRIBUTION in tiers:
            learn_score += 12.0
            evidence_bullets.append("自学证据：对上游开源库有实质性净改动贡献")
        elif OriginalityTier.OSS_COSMETIC_FORK in tiers:
            learn_score -= 16.0
            evidence_bullets.append("自学风险：Fork 开源库仅做外观/文案轻改")

    if scoring is not None:
        g_dim = next((d for d in scoring.dimension_scores if d.dim_id == "dim_growth_signal" and not d.is_missing), None)
        if g_dim is not None:
            learn_score += (g_dim.effective_level - 1.5) * 8.0

    if exam is not None:
        code_ratio = float(exam.part1_code_score) / 70.0
        learn_score += (code_ratio - 0.6) * 20.0
        if exam.part1_code_score >= 60.0:
            evidence_bullets.append(f"迁移证据：迷你 Agent 项目实战获 {exam.part1_code_score}/70")

    if interview is not None:
        deep_turns = [
            t for t in interview.turns
            if str(t.get("intent_tag") or "") in {"设计取舍深挖", "证据施压与拷打", "开发与AI习惯侧写", "自学与内驱探索", "架构定力辨伪"}
            or str(t.get("layer_id", "")) in {"D3_SCAR_TRADEOFF", "D4_COUNTERFACTUAL"}
        ]
        subst_deep = sum(1 for t in deep_turns if str(t.get("verdict", "")) == "SUBSTANTIVE")
        evaded_deep = sum(1 for t in deep_turns if str(t.get("verdict", "")) in {"EVASIVE", "FLAW_EXPOSED"})
        learn_score += subst_deep * 4.5 - evaded_deep * 6.0
        if subst_deep >= 1:
            evidence_bullets.append(f"推理证据：自由深挖追问扎实回答 {subst_deep} 轮")
        if interview.person_portrait:
            f_map = {str(x.get("facet_id")): float(x.get("score", 55.0)) for x in (interview.person_portrait.get("facet_scores") or [])}
            if "F4_LEARNING_AND_CURIOSITY" in f_map:
                learn_score += (f_map["F4_LEARNING_AND_CURIOSITY"] - 55.0) * 0.35
            if "F3_DEV_AND_AI_HABITS" in f_map:
                evidence_bullets.append(f"开发/AI习惯分 {f_map['F3_DEV_AND_AI_HABITS']:.0f}：{interview.person_portrait.get('dev_ai_habits', {}).get('summary', '')}")
            if "F5_PERSONALITY_AND_COLLAB" in f_map:
                p_col = interview.person_portrait.get("personality_collab", {})
                evidence_bullets.append(f"性格归因：{p_col.get('attribution_style', '')} · {p_col.get('challenge_stance', '')}")

    # 2. AI 驾驭与防幻觉意识（ai_native_consciousness）
    ai_score = 52.0
    if forensic is not None:
        ops_scores = [a.agentops_tier_and_checks.score for a in forensic.repo_audits if a.agentops_tier_and_checks is not None]
        if ops_scores:
            avg_ops = sum(ops_scores) / len(ops_scores)
            ai_score += (avg_ops - 60.0) * 0.25
            evidence_bullets.append(f"AI 工程证据：AgentOPS 卫生体检均分 {avg_ops:.0f}")
        kb_v = str(forensic.kb_similarity_and_benchmark.get("verdict") or "")
        if kb_v == "EXCEEDS_BENCHMARK":
            ai_score += 8.0
        elif kb_v == "TEMPLATE_COPY":
            ai_score -= 10.0

    if exam is not None:
        ai_score += (float(exam.part2_design_score) / 30.0 - 0.5) * 30.0
        if exam.part2_design_score >= 22.0:
            evidence_bullets.append(f"AI 意识证据：实战场景问答获 {exam.part2_design_score}/30")

    if interview is not None:
        flags = set(interview.flags)
        if "BAIT_DEFEATED" in flags:
            ai_score += 18.0
            evidence_bullets.append("防盲从证据：" + _bait_detail(interview, "BAIT_DEFEATED"))
        elif "BAIT_SWALLOWED" in flags:
            ai_score -= 22.0
            evidence_bullets.append("AI 风险：" + _bait_detail(interview, "BAIT_SWALLOWED"))
        if interview.focus_violation_level == FocusViolationLevel.CRITICAL:
            ai_score -= 18.0
            evidence_bullets.append("完整性风险：面试期间触发 CRITICAL 切屏/异常注入")
        elif interview.focus_violation_level == FocusViolationLevel.WARN:
            ai_score -= 6.0

    # 3. 工程边界与落地克制度（engineering_taste_boundary）
    taste_score = 58.0
    if forensic is not None:
        ux_items = [a.docker_blind_ux_report for a in forensic.repo_audits if a.docker_blind_ux_report and a.docker_blind_ux_report.boot_status == "BOOTED"]
        if ux_items:
            ux = ux_items[0]
            ux_avg = (ux.error_recovery_score + ux.completeness_score + ux.logic_score) / 3.0
            taste_score += (ux_avg - 60.0) * 0.45
            evidence_bullets.append(f"落地证据：盲盒实测容错/闭环/逻辑均分 {ux_avg:.1f}")
        gaps = sum(len(a.agentops_tier_and_checks.readme_vs_runtime_gaps) for a in forensic.repo_audits if a.agentops_tier_and_checks)
        if gaps > 0:
            taste_score -= min(24.0, gaps * 12.0)
            evidence_bullets.append(f"夸大风险：README 与实测存在 {gaps} 处明显偏差")
        for a in forensic.repo_audits:
            gf = a.git_forensics or {}
            if gf.get("bulk_dump_suspected"):
                taste_score -= 10.0
                evidence_bullets.append(f"Git 风险：仓库仅 {gf.get('commit_count', 0)} 次大体积突击提交，缺少渐进演进")
            elif int(gf.get("fix_or_test_commits", 0)) >= 2 and int(gf.get("active_days", 0)) >= 2:
                learn_score += 6.0
                evidence_bullets.append(
                    f"Git 演进：跨 {gf.get('active_days')} 天共 {gf.get('commit_count')} 次提交（含 {gf.get('fix_or_test_commits')} 次修复/单测迭代）"
                )
        bg_align = forensic.mandatory_five_reviews.get("_background_project_alignment")
        if isinstance(bg_align, dict) and bg_align.get("overall_verdict"):
            bg_v = str(bg_align.get("overall_verdict")).upper()
            if bg_v == "COHERENT":
                taste_score += 5.0
            else:
                taste_score -= 8.0
                evidence_bullets.append(f"背景错位：{bg_v}（{str(bg_align.get('reasoning') or '')[:70]}）")
    if scoring is not None:
        downgraded_cnt = sum(1 for d in scoring.dimension_scores if d.downgraded)
        if downgraded_cnt > 0:
            taste_score -= min(18.0, downgraded_cnt * 6.0)
            evidence_bullets.append(f"引证风险：{downgraded_cnt} 个维度因缺少原文引证被强降档")
        elif scoring.authenticity_confidence >= 80.0:
            taste_score += 10.0

    learn_s = _clamp100(learn_score)
    ai_s = _clamp100(ai_score)
    taste_s = _clamp100(taste_score)
    avg_meta = (learn_s + ai_s + taste_s) / 3.0

    if interview is not None and ("BAIT_SWALLOWED" in interview.flags or interview.focus_violation_level == FocusViolationLevel.CRITICAL):
        profile_tag = "高危代答/幻觉顺从"
    elif avg_meta >= 78.0 and ai_s >= 75.0:
        profile_tag = "高潜自驱 × AI 驾驭者"
    elif avg_meta >= 62.0:
        profile_tag = "稳健工程执行者"
    else:
        profile_tag = "模板依赖型初级"

    return {
        "candidate_id": candidate_id,
        "self_learning_agility": learn_s,
        "ai_native_consciousness": ai_s,
        "engineering_taste_boundary": taste_s,
        "composite_meta_score": round(avg_meta, 1),
        "profile_tag": profile_tag,
        "evidence_bullets": evidence_bullets[:6],
    }
