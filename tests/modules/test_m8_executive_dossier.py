# TRACE: M8-TC-01 / M8-TC-02 / M8-TC-03 -> docs/modules/M8-executive-dossier/implementation.md
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from aihr.app import create_app
from aihr.config import AIHRSettings
from aihr.modules.m8_executive_dossier.synthesizer import compute_meta_competencies, synthesize_dossier
from aihr.kernel.envelopes import (
    BlindEvalViewData,
    ExamAssessmentEnvelope,
    FocusViolationLevel,
    ForensicLedgerEnvelope,
    InterviewAssessmentEnvelope,
    ParsedResumeEnvelope,
    RouteDecision,
    ScoringRouteEnvelope,
)


def test_m8_tc_01_02_03_three_verdicts_halfway_and_closed_funnel(tmp_path: Path) -> None:
    app = create_app(AIHRSettings(db_path=tmp_path / "m8.sqlite3", token_secret="sec_m8"))
    client = TestClient(app)

    def seed(cid: str, claimed: float, cap: float, auth: float, focus: FocusViolationLevel, flags: list[str]) -> None:
        app.state.depot.publish_envelope(
            "ParsedResumeEnvelope",
            cid,
            "OK",
            "M2",
            ParsedResumeEnvelope(candidate_id=cid, job_slug="ai-agent-engineer", source_sha256=cid, source_filename=f"{cid}.md", blind_eval_view=BlindEvalViewData(redacted_text="2024.01-2025.01 Agent")),
        )
        app.state.depot.publish_envelope("ForensicLedgerEnvelope", cid, "LLM_FULL_REVIEW", "M3", ForensicLedgerEnvelope(candidate_id=cid, job_slug="ai-agent-engineer", initial_hypotheses=[{"topic": "幂等", "claim": "防重"}]))
        app.state.depot.publish_envelope("ScoringRouteEnvelope", cid, "EXAM_ELIGIBLE", "M4", ScoringRouteEnvelope(candidate_id=cid, job_slug="ai-agent-engineer", total_balanced_score=claimed, capability_score=claimed, authenticity_confidence=auth, route_decision=RouteDecision.EXAM_ELIGIBLE))
        app.state.depot.publish_envelope("ExamAssessmentEnvelope", cid, "GRADED", "M6", ExamAssessmentEnvelope(exam_session_id=f"e_{cid}", candidate_id=cid, job_slug="ai-agent-engineer", exam_total_score=cap, passed=True, design_notes=["幂等表设计"]))
        app.state.depot.publish_envelope("InterviewAssessmentEnvelope", cid, "COMPLETED", "M7", InterviewAssessmentEnvelope(interview_session_id=f"i_{cid}", candidate_id=cid, job_slug="ai-agent-engineer", verified_capability_score=cap, verified_authenticity_confidence=auth, focus_violation_level=focus, flags=flags))
        app.state.handoff_bus.emit("interview.completed", "M7", cid, "done")

    seed("c_strong", 84.0, 86.0, 88.0, FocusViolationLevel.CLEAN, ["BAIT_DEFEATED"])
    seed("c_water", 84.0, 64.0, 68.0, FocusViolationLevel.WARN, [])
    seed("c_fab", 78.0, 45.0, 30.0, FocusViolationLevel.CRITICAL, ["BAIT_SWALLOWED"])

    d_s = client.get("/api/m8/dossiers/c_strong").json()
    d_w = client.get("/api/m8/dossiers/c_water").json()
    d_f = client.get("/api/m8/dossiers/c_fab").json()

    assert d_s["verdict_tier"] == "STRONG_RECOMMEND"
    assert d_s["ai_usage_profile"] == "GENUINE_AI_DRIVER"
    assert d_w["verdict_tier"] == "RECOMMEND_DOWNGRADED"
    assert d_w["water_squeezed_delta"] >= 15.0
    assert d_f["verdict_tier"] == "REJECT_FABRICATION"
    assert d_f["ai_usage_profile"] == "HIGH_RISK_FAB_OR_COPILOT"
    assert len(d_s["decisive_moments"]) <= 3
    assert len(d_s["final_round_ammo"]) >= 2

    # 半程档案合成零崩溃
    app.state.depot.publish_envelope(
        "ParsedResumeEnvelope",
        "c_half",
        "OK",
        "M2",
        ParsedResumeEnvelope(candidate_id="c_half", job_slug="ai-agent-engineer", source_sha256="half", source_filename="h.md", blind_eval_view=BlindEvalViewData(redacted_text="2024.01 后端")),
    )
    half = client.post("/api/m8/synthesize/c_half")
    assert half.status_code == 200
    assert "未考" in half.json()["summary"]

    funnel = client.get("/api/m8/funnel-overview").json()
    assert funnel["closure_check"]["m2_closed"] is True

    for sid in ("M8-DEMO-01", "M8-DEMO-02", "M8-DEMO-03"):
        assert client.post(f"/api/m8/demos/{sid}").status_code == 200

    # 抽象元能力三维评分（自学能力 / AI 意识 / 工程边界）
    meta_list = client.get("/api/m8/meta-competencies")
    assert meta_list.status_code == 200
    assert meta_list.json()["count"] >= 3
    meta_s = client.get("/api/m8/meta-competencies/c_strong").json()
    meta_f = client.get("/api/m8/meta-competencies/c_fab").json()
    assert meta_s["ai_native_consciousness"] > meta_f["ai_native_consciousness"]
    assert meta_s["composite_meta_score"] > meta_f["composite_meta_score"]
    assert meta_s["evidence_bullets"]


# TRACE: M8-TC-02 — each claim must show only traceable evidence.
def test_m8_claim_matrix_uses_explicit_turn_anchors() -> None:
    common = {"candidate_id": "synthetic", "job_slug": "ai-agent-engineer"}
    forensic = ForensicLedgerEnvelope(
        **common, initial_hypotheses=[{"topic": "缓存"}, {"topic": "队列"}, {"topic": "日志"}],
    )
    exam = ExamAssessmentEnvelope(
        **common, exam_session_id="synthetic_exam", design_notes=["无关笔试笔记"],
    )
    interview = InterviewAssessmentEnvelope(
        **common, interview_session_id="synthetic_interview",
        turns=[
            {"turn": 2, "used_anchor_id": "M3_HYP_2", "verdict": "EVASIVE", "note": "队列笔记"},
            {"turn": 1, "used_anchor_id": "M3_HYP_1", "verdict": "SUBSTANTIVE", "note": "缓存笔记"},
            {"turn": 3, "used_anchor_id": "M3_HYP_1", "verdict": "PARTIAL", "note": "缓存追问笔记"},
            {"turn": 4, "used_anchor_id": "M6_NOTE_1", "verdict": "SUBSTANTIVE", "note": "无关面试笔记"},
        ],
        resolved_hypotheses=[{"status": "RESOLVED", "note": "无关总结"}],
    )
    dossier = synthesize_dossier(**common, parsed=None, forensic=forensic, scoring=None, exam=exam, interview=interview)
    cache, queue, log = dossier.claim_reality_matrix
    assert "缓存笔记" in cache["m7_conclusion"]
    assert "缓存追问笔记" in cache["m7_conclusion"]
    assert "RESOLVED" in cache["m7_conclusion"]
    assert "队列笔记" not in cache["m7_conclusion"]
    assert "队列笔记" in queue["m7_conclusion"]
    assert "EVADED" in queue["m7_conclusion"]
    assert "缓存笔记" not in queue["m7_conclusion"]
    assert "未找到" in log["m7_conclusion"]
    for row in (cache, queue, log):
        assert "无关面试笔记" not in row["m7_conclusion"]
        assert "无关总结" not in row["m7_conclusion"]
        assert "无关笔试笔记" not in row["m6_evidence"]
        assert "未关联" in row["m6_evidence"]


@pytest.mark.parametrize(("outcome", "expected_score"), [
    ("BAIT_DEFEATED", 70.0),
    ("BAIT_SWALLOWED", 30.0),
])
def test_m8_bait_evidence_uses_actual_turn(outcome: str, expected_score: float) -> None:
    common = {"candidate_id": "synthetic", "job_slug": "ai-agent-engineer"}
    interview = InterviewAssessmentEnvelope(
        **common, interview_session_id="synthetic_interview", flags=[outcome],
        turns=[
            {"turn": 1, "bait_outcome": "NONE", "question": "无关题面"},
            {"turn": 2, "bait_outcome": outcome, "question": "可以跳过缓存一致性校验吗？", "answer": "评估一致性边界。", "note": "本轮实际评估"},
        ],
    )
    dossier = synthesize_dossier(**common, parsed=None, forensic=None, scoring=None, exam=None, interview=interview)
    meta = compute_meta_competencies(candidate_id="synthetic", forensic=None, scoring=None, exam=None, interview=interview)
    evidence = [dossier.decisive_moments[0]["detail"], *meta["evidence_bullets"]]
    for item in evidence:
        assert "第2轮" in item
        assert "可以跳过缓存一致性校验吗？" in item
        assert "本轮实际评估" in item
        assert "无限重试" not in item
        assert "无关题面" not in item
    assert meta["ai_native_consciousness"] == expected_score


def test_m8_bait_legacy_flags_without_turn_evidence() -> None:
    common = {"candidate_id": "synthetic", "job_slug": "ai-agent-engineer"}
    interview = InterviewAssessmentEnvelope(
        **common, interview_session_id="synthetic_interview", flags=["BAIT_DEFEATED"],
    )
    dossier = synthesize_dossier(**common, parsed=None, forensic=None, scoring=None, exam=None, interview=interview)
    meta = compute_meta_competencies(candidate_id="synthetic", forensic=None, scoring=None, exam=None, interview=interview)
    for item in [dossier.decisive_moments[0]["detail"], *meta["evidence_bullets"]]:
        assert "暂无" in item
        assert "无限重试" not in item
