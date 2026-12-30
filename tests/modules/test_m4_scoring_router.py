# TRACE: M4-TC-01 / M4-TC-02 / M4-TC-03 / M4-TC-04 -> docs/modules/M4-scoring-router/implementation.md
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from aihr.app import create_app
from aihr.config import AIHRSettings
from aihr.kernel.envelopes import (
    BlindEvalViewData,
    ConfidenceAdjustment,
    DimensionScore,
    ForensicLedgerEnvelope,
    ParsedResumeEnvelope,
    RouteDecision,
)
from aihr.modules.m4_scoring_router.balanced_math import compute_balanced_score
from aihr.modules.m4_scoring_router.rubric_analyzer import build_verified_dimension_scores


def test_m4_tc_01_fake_quote_downgraded(tmp_path: Path) -> None:
    app = create_app(AIHRSettings(db_path=tmp_path / "m4.sqlite3", token_secret="sec_m4"))
    bp = app.state.depot.require_blueprint("ai-agent-engineer")
    forensic = ForensicLedgerEnvelope(
        candidate_id="c_q",
        job_slug=bp.slug,
        mandatory_five_reviews={
            "_dimension_assessments": [
                {"dim_id": "dim_system_design", "raw_level": 3, "evidence_quote": "原文里根本没有这句话"},
            ]
        },
    )
    dims = build_verified_dimension_scores(bp, forensic, "我用 Python 写了简单脚本。")
    sd = next(d for d in dims if d.dim_id == "dim_system_design")
    assert sd.raw_level == 3
    assert sd.effective_level == 1
    assert sd.downgraded is True


def test_m4_tc_02_weight_cap_decay_and_no_repo_renorm() -> None:
    dims6 = [
        DimensionScore(dim_id=f"d{i}", title=f"维度{i}", raw_level=2, effective_level=2, raw_weight=w)
        for i, w in enumerate([0.45, 0.20, 0.15, 0.10, 0.05, 0.05])
    ]
    adjs = [
        ConfidenceAdjustment(code="ORIGINAL_TOY_BOOST", delta=15.0, reason="toy"),
        ConfidenceAdjustment(code="FORK:a", delta=-12.0, reason="1"),
        ConfidenceAdjustment(code="FORK:b", delta=-12.0, reason="2"),
        ConfidenceAdjustment(code="FORK:c", delta=-12.0, reason="3"),
    ]
    r6 = compute_balanced_score(dims6, adjs)
    assert max(d.effective_weight for d in r6.dimension_scores) <= 0.2501
    assert r6.weight_cap_verified is True
    negs = [a.delta for a in r6.adjustments if a.delta < 0]
    assert negs == [-8.0, -4.0, -2.0]
    bonus = [a.delta for a in r6.adjustments if a.delta > 0]
    assert bonus == [10.0]

    # 无公开仓 4/6 平滑重归一化不按 0 分拉低
    dims4 = [d.model_copy(update={"is_missing": True}) if d.dim_id in {"d4", "d5"} else d for d in dims6]
    r4 = compute_balanced_score(dims4, [])
    assert r4.coverage_ratio == "4/6"
    assert r4.capability_score == r6.capability_score


def test_m4_tc_03_and_04_quarantine_sync_and_demos(tmp_path: Path) -> None:
    app = create_app(AIHRSettings(db_path=tmp_path / "m4_s.sqlite3", token_secret="sec_m4"))
    client = TestClient(app)

    app.state.depot.publish_envelope(
        "ParsedResumeEnvelope",
        "c_quar",
        "OK",
        "M2",
        ParsedResumeEnvelope(
            candidate_id="c_quar",
            job_slug="ai-agent-engineer",
            source_sha256="s1",
            source_filename="a.md",
            blind_eval_view=BlindEvalViewData(redacted_text="2024.01-2025.01 后端研发"),
        ),
    )
    app.state.depot.publish_envelope(
        "ForensicLedgerEnvelope",
        "c_quar",
        "QUARANTINE_RETRY",
        "M3",
        ForensicLedgerEnvelope(candidate_id="c_quar", job_slug="ai-agent-engineer", analysis_mode="QUARANTINE_RETRY"),
    )
    r = client.post("/api/m4/evaluate/c_quar")
    assert r.status_code == 200
    assert r.json()["route_decision"] == RouteDecision.QUARANTINE_RETRY.value

    for sid in ("M4-DEMO-01", "M4-DEMO-02", "M4-DEMO-03"):
        dr = client.post(f"/api/m4/demos/{sid}")
        assert dr.status_code == 200


def test_m4_tc_05_objective_repo_ux_anchoring_prevents_resume_brag_inflation(tmp_path: Path) -> None:
    from aihr.kernel.envelopes import AgentOpsCheckResult, DockerBlindUxReport, OriginalityTier, OssUpstreamDiff, RepoAuditItem

    app = create_app(AIHRSettings(db_path=tmp_path / "m4_obj.sqlite3", token_secret="sec_m4"))
    bp = app.state.depot.require_blueprint("ai-agent-engineer")
    resume_txt = "本项目交互体验极佳、零配置开箱即用，是我独立编写的核心原创框架。"
    forensic = ForensicLedgerEnvelope(
        candidate_id="c_obj",
        job_slug=bp.slug,
        mandatory_five_reviews={
            "_dimension_assessments": [
                {"dim_id": "dim_repo_originality", "raw_level": 3, "evidence_quote": "独立编写的核心原创框架"},
                {"dim_id": "dim_product_ux", "raw_level": 3, "evidence_quote": "交互体验极佳、零配置开箱即用"},
                {"dim_id": "dim_agent_ops", "raw_level": 3, "evidence_quote": "零配置开箱即用"},
            ]
        },
        repo_audits=[
            RepoAuditItem(
                repo_url="https://github.com/u/forked",
                originality_tier=OriginalityTier.OSS_COSMETIC_FORK,
                oss_upstream_diff=OssUpstreamDiff(upstream_repo="https://github.com/up/repo", net_changed_files=1),
                agentops_tier_and_checks=AgentOpsCheckResult(
                    tier="T1",
                    triggered_checks=[{"check_id": "OPS-01", "title": "零明文密钥", "passed": False, "detail": "检出 sk- 明文"}],
                    score=40.0,
                ),
                docker_blind_ux_report=DockerBlindUxReport(boot_status="SKIPPED_NO_REPO"),
            )
        ],
    )
    dims = build_verified_dimension_scores(bp, forensic, resume_txt)
    by_id = {d.dim_id: d for d in dims}
    # 1. 套壳 Fork 严禁拿 3 档原创度
    assert by_id["dim_repo_originality"].effective_level == 1
    # 2. Docker 未实际运行时 dim_product_ux 必须标 is_missing=True，严禁拿简历自吹文字顶替盲盒体验分
    assert by_id["dim_product_ux"].is_missing is True
    # 3. 检出明文密钥硬编码时 dim_agent_ops 强制压为 0 档
    assert by_id["dim_agent_ops"].effective_level == 0
