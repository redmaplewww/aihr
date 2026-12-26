# TRACE: M5-TC-01 / M5-TC-02 / M5-TC-03 -> docs/modules/M5-outbox-gate/implementation.md
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from aihr.app import create_app
from aihr.config import AIHRSettings
from aihr.kernel.depot import HandoffPreconditionError
from aihr.kernel.envelopes import (
    BlindEvalViewData,
    ExamAssessmentEnvelope,
    IdentityVaultData,
    ParsedResumeEnvelope,
    RouteDecision,
    ScoringRouteEnvelope,
)
from aihr.kernel.security import TokenSecurityError, verify_purpose_token


def _seed_candidate(app: object, cid: str, *, email_verified: bool, decision: RouteDecision) -> None:
    app.state.depot.publish_envelope(
        "ParsedResumeEnvelope",
        cid,
        "OK",
        "M2",
        ParsedResumeEnvelope(
            candidate_id=cid,
            job_slug="ai-agent-engineer",
            source_sha256=f"sha_{cid}",
            source_filename="r.md",
            identity_vault=IdentityVaultData(raw_name="测试者", raw_email="ok@example.com", email_verified=email_verified),
            blind_eval_view=BlindEvalViewData(redacted_text="2024.01-2025.01 AI Agent"),
        ),
    )
    app.state.depot.publish_envelope(
        "ScoringRouteEnvelope",
        cid,
        decision.value,
        "M4",
        ScoringRouteEnvelope(
            candidate_id=cid,
            job_slug="ai-agent-engineer",
            total_balanced_score=78.0,
            capability_score=78.0,
            authenticity_confidence=55.0 if decision == RouteDecision.PAUSED_GRAY_REVIEW else 82.0,
            route_decision=decision,
        ),
    )


def test_m5_tc_01_gray_queue_and_manual_approve(tmp_path: Path) -> None:
    app = create_app(AIHRSettings(db_path=tmp_path / "m5.sqlite3", token_secret="sec_m5"))
    client = TestClient(app)
    _seed_candidate(app, "c_gray", email_verified=True, decision=RouteDecision.PAUSED_GRAY_REVIEW)
    app.state.handoff_bus.emit("scoring.routed", "M4", "c_gray", "gray")

    q = client.get("/api/m5/gray-queue").json()["items"]
    assert any(x["candidate_id"] == "c_gray" for x in q)

    dec = client.post("/api/m5/gray-queue/c_gray/decide", json={"decision": "approve_exam", "reviewer": "hr"})
    assert dec.status_code == 200
    assert dec.json()["invitation"]["outbox_status"] == "PENDING_APPROVAL"


def test_m5_tc_02_approval_gate_and_exam_reflow(tmp_path: Path) -> None:
    app = create_app(AIHRSettings(db_path=tmp_path / "m5_2.sqlite3", token_secret="sec_m5"))
    client = TestClient(app)
    _seed_candidate(app, "c_pass", email_verified=True, decision=RouteDecision.EXAM_ELIGIBLE)
    app.state.handoff_bus.emit("scoring.routed", "M4", "c_pass", "pass")

    outbox = client.get("/api/m5/outbox").json()["outbox"]
    exam_inv = next(o for o in outbox if o["candidate_id"] == "c_pass" and o["invite_type"] == "EXAM")
    with pytest.raises(HandoffPreconditionError):
        app.state.depot.require_active_invitation(exam_inv["signed_token"], "EXAM")

    r_app = client.post(f"/api/m5/outbox/{exam_inv['outbox_id']}/approve", json={"reviewer": "hr"})
    assert r_app.status_code == 200
    assert r_app.json()["outbox_status"] == "SENT"
    assert app.state.depot.require_active_invitation(exam_inv["signed_token"], "EXAM").outbox_status == "SENT"

    # 模拟 M6 笔试及格回流触发自动生成面试邀约函
    app.state.depot.publish_envelope(
        "ExamAssessmentEnvelope",
        "c_pass",
        "GRADED",
        "M6",
        ExamAssessmentEnvelope(
            exam_session_id="exm_1",
            candidate_id="c_pass",
            job_slug="ai-agent-engineer",
            exam_total_score=80.0,
            passed=True,
        ),
    )
    app.state.handoff_bus.emit("exam.graded", "M6", "c_pass", "passed")
    outbox2 = client.get("/api/m5/outbox").json()["outbox"]
    assert any(o["candidate_id"] == "c_pass" and o["invite_type"] == "INTERVIEW" for o in outbox2)


def test_m5_tc_03_unverified_email_block_and_token_isolation(tmp_path: Path) -> None:
    app = create_app(AIHRSettings(db_path=tmp_path / "m5_3.sqlite3", token_secret="sec_m5"))
    client = TestClient(app)
    _seed_candidate(app, "c_badmail", email_verified=False, decision=RouteDecision.EXAM_ELIGIBLE)
    app.state.handoff_bus.emit("scoring.routed", "M4", "c_badmail", "bad email")
    outbox = client.get("/api/m5/outbox").json()["outbox"]
    item = next(o for o in outbox if o["candidate_id"] == "c_badmail")
    assert item["outbox_status"] == "BLOCKED_INVALID_EMAIL"
    assert client.post(f"/api/m5/outbox/{item['outbox_id']}/approve").status_code == 409

    with pytest.raises(TokenSecurityError):
        verify_purpose_token(item["signed_token"], "INTERVIEW", "sec_m5")

    for sid in ("M5-DEMO-01", "M5-DEMO-02", "M5-DEMO-03"):
        assert client.post(f"/api/m5/demos/{sid}").status_code == 200
