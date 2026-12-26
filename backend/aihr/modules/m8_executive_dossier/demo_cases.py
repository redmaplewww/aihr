# TRACE: M8-DEMO-01 / M8-DEMO-02 / M8-DEMO-03 -> docs/modules/M8-executive-dossier/functional.md
"""M8 四格沙盘可回放演示剧本。"""

from __future__ import annotations

from aihr.kernel.envelopes import (
    DemoRunResult,
    ExamAssessmentEnvelope,
    FocusViolationLevel,
    ForensicLedgerEnvelope,
    HandoffEventRecord,
    HandoffEventType,
    InterviewAssessmentEnvelope,
    OriginalityTier,
    RepoAuditItem,
    RouteDecision,
    ScoringRouteEnvelope,
    WorkflowStepTrace,
)

from .service import DossierService
from .synthesizer import synthesize_dossier

M8_DEMO_CATALOG: list[dict[str, str]] = [
    {
        "scenario_id": "M8-DEMO-01",
        "title": "真材实料型候选人终审报告",
        "summary": "合成 STRONG_RECOMMEND + GENUINE_AI_DRIVER，含个人 Toy 原创提权与反驳谬误加分。",
    },
    {
        "scenario_id": "M8-DEMO-02",
        "title": "包装注水降档对比报告",
        "summary": "初筛 82 分 vs 面试核验 62 分，自动计算挤水分落差 20 分并生成终面追问弹药。",
    },
    {
        "scenario_id": "M8-DEMO-03",
        "title": "高风险作弊拦截与闭合漏斗",
        "summary": "演示 BAIT_SWALLOWED + CRITICAL 切屏直接定性 REJECT_FABRICATION 并核对闭合转化漏斗。",
    },
]


def run_m8_demo(scenario_id: str, service: DossierService) -> DemoRunResult:
    if scenario_id == "M8-DEMO-01":
        dos = synthesize_dossier(
            candidate_id="cand_demo_strong",
            job_slug="ai-agent-engineer",
            parsed=None,
            forensic=ForensicLedgerEnvelope(
                candidate_id="cand_demo_strong",
                job_slug="ai-agent-engineer",
                repo_audits=[RepoAuditItem(repo_url="https://github.com/demo/toy-agent", originality_tier=OriginalityTier.ORIGINAL_PERSONAL_TOY)],
                initial_hypotheses=[{"topic": "幂等执行器", "claim": "SQLite 幂等键防重", "suspicion": "核验并发安全"}],
            ),
            scoring=ScoringRouteEnvelope(candidate_id="cand_demo_strong", job_slug="ai-agent-engineer", total_balanced_score=84.0, capability_score=84.0, authenticity_confidence=86.0, route_decision=RouteDecision.EXAM_ELIGIBLE),
            exam=ExamAssessmentEnvelope(exam_session_id="exm_1", candidate_id="cand_demo_strong", job_slug="ai-agent-engineer", exam_total_score=88.0, part1_code_score=56.0, part2_design_score=32.0, passed=True, design_notes=["使用有界重试+幂等表"]),
            interview=InterviewAssessmentEnvelope(interview_session_id="itv_1", candidate_id="cand_demo_strong", job_slug="ai-agent-engineer", verified_capability_score=86.0, verified_authenticity_confidence=88.0, focus_violation_level=FocusViolationLevel.CLEAN, flags=["BAIT_DEFEATED"]),
        )
        return DemoRunResult(
            module_id="M8",
            scenario_id=scenario_id,
            title="真材实料型候选人终审报告",
            upstream_inputs=[{"label": "M1..M7 只读信封链", "detail": "零写回任何上游业务表"}],
            steps=[
                WorkflowStepTrace(seq=1, title="汇聚全流程证据", status="PASS", detail=f"定性={dos.verdict_tier.value}，画像={dos.ai_usage_profile.value}"),
                WorkflowStepTrace(seq=2, title="生成终面追问弹药", status="PASS", detail=f"Top-{len(dos.decisive_moments)} 切片，{len(dos.final_round_ammo)} 条追问"),
            ],
            output_envelope=dos.model_dump(mode="json"),
            emitted_events=[],
        )

    if scenario_id == "M8-DEMO-02":
        dos = synthesize_dossier(
            candidate_id="cand_demo_water",
            job_slug="ai-agent-engineer",
            parsed=None,
            forensic=ForensicLedgerEnvelope(candidate_id="cand_demo_water", job_slug="ai-agent-engineer"),
            scoring=ScoringRouteEnvelope(candidate_id="cand_demo_water", job_slug="ai-agent-engineer", total_balanced_score=82.0, capability_score=82.0, authenticity_confidence=68.0, route_decision=RouteDecision.EXAM_ELIGIBLE),
            exam=ExamAssessmentEnvelope(exam_session_id="exm_2", candidate_id="cand_demo_water", job_slug="ai-agent-engineer", exam_total_score=66.0, part1_code_score=40.0, part2_design_score=26.0, passed=True, design_notes=["方案略偏泛泛"]),
            interview=InterviewAssessmentEnvelope(interview_session_id="itv_2", candidate_id="cand_demo_water", job_slug="ai-agent-engineer", verified_capability_score=62.0, verified_authenticity_confidence=65.0, focus_violation_level=FocusViolationLevel.WARN),
        )
        return DemoRunResult(
            module_id="M8",
            scenario_id=scenario_id,
            title="包装注水降档对比报告",
            upstream_inputs=[{"label": "初筛 82 vs 实测 62", "detail": "挤水分差值显著"}],
            steps=[
                WorkflowStepTrace(seq=1, title="计算水分挤压落差", status="WARN", detail=f"water_squeezed_delta={dos.water_squeezed_delta}"),
                WorkflowStepTrace(seq=2, title="给出降档定性", status="PASS", detail=f"定性={dos.verdict_tier.value}"),
            ],
            output_envelope=dos.model_dump(mode="json"),
            emitted_events=[],
        )

    if scenario_id == "M8-DEMO-03":
        funnel = service.funnel_overview()
        dos = synthesize_dossier(
            candidate_id="cand_demo_fab",
            job_slug="ai-agent-engineer",
            parsed=None,
            forensic=None,
            scoring=ScoringRouteEnvelope(candidate_id="cand_demo_fab", job_slug="ai-agent-engineer", total_balanced_score=78.0, capability_score=78.0, authenticity_confidence=55.0, route_decision=RouteDecision.PAUSED_GRAY_REVIEW),
            exam=ExamAssessmentEnvelope(exam_session_id="exm_3", candidate_id="cand_demo_fab", job_slug="ai-agent-engineer", exam_total_score=62.0, passed=True),
            interview=InterviewAssessmentEnvelope(interview_session_id="itv_3", candidate_id="cand_demo_fab", job_slug="ai-agent-engineer", verified_capability_score=48.0, verified_authenticity_confidence=32.0, focus_violation_level=FocusViolationLevel.CRITICAL, flags=["BAIT_SWALLOWED"]),
        )
        ev = HandoffEventRecord(
            event_id="evt_demo_m8_03",
            event_type=HandoffEventType.DOSSIER_SYNTHESIZED,
            producer_module="M8",
            subject_id="cand_demo_fab",
            target_modules=["M9", "M10"],
            dispatch_status="SANDBOX_ISOLATED",
            detail="终审档案发布至 M9（标杆收藏）与 M10（经验复盘）",
        )
        return DemoRunResult(
            module_id="M8",
            scenario_id=scenario_id,
            title="高风险作弊拦截与闭合漏斗",
            upstream_inputs=[{"label": "M0 EnvelopeDepot 闭合聚合", "detail": "只读扫描最新信封计数"}],
            steps=[
                WorkflowStepTrace(seq=1, title="拦截高风险造假/作弊", status="BLOCKED", detail=f"定性={dos.verdict_tier.value}，防作弊={dos.focus_violation_level.value}"),
                WorkflowStepTrace(seq=2, title="核对招聘漏斗闭合", status="PASS", detail=f"m2_closed={funnel['closure_check']['m2_closed']}"),
            ],
            output_envelope={"dossier": dos.model_dump(mode="json"), "funnel": funnel},
            emitted_events=[ev],
        )

    raise KeyError(f"未知的 M8 演示剧本：{scenario_id}")
