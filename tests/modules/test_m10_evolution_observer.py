# TRACE: M10-TC-01..04 -> docs/modules/M10-evolution-observer/implementation.md
from __future__ import annotations

import json
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from aihr.app import create_app
from aihr.config import AIHRSettings
from aihr.kernel.envelopes import ForensicLedgerEnvelope, RouteDecision, ScoringRouteEnvelope
from aihr.kernel.llm_gateway import OpenAICompatibleGateway


def _mock_synth_gateway() -> OpenAICompatibleGateway:
    body = {
        "proposals": [
            {
                "title": "关注 SQLite 幂等与故障回放",
                "target_stage": "M3_REVIEW_APPENDIX",
                "judgment_guide": "识别自研项目是否写明真实故障回放集与幂等边界。",
                "positive_examples": ["40 条故障回放"],
                "negative_examples": ["仅写 SQLite 增删改查"],
                "match_keywords": ["SQLite", "故障回放"],
            }
        ]
    }
    return OpenAICompatibleGateway(
        api_key="k",
        model="m",
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(body, ensure_ascii=False)}}]})),
    )


def test_m10_tc_01_02_03_04_observe_synthesize_backtest_approve_rollback(tmp_path: Path) -> None:
    app = create_app(
        AIHRSettings(db_path=tmp_path / "m10.sqlite3", token_secret="sec_m10"),
        llm_gateway=_mock_synth_gateway(),
    )
    client = TestClient(app)

    # 1. M3 自由洞察线索 + 分差背离自动采集
    app.state.depot.publish_envelope(
        "ForensicLedgerEnvelope",
        "c_obs_1",
        "LLM_FULL_REVIEW",
        "M3",
        ForensicLedgerEnvelope(
            candidate_id="c_obs_1",
            job_slug="ai-agent-engineer",
            observation_candidates=[
                {"signal_type": "NEW_PATTERN", "summary": "候选人套壳包装 1"},
                {"signal_type": "NEW_PATTERN", "summary": "候选人套壳包装 2"},
                {"signal_type": "HIDDEN_GEM", "summary": "自研故障回放 3"},
            ],
        ),
    )
    app.state.handoff_bus.emit("forensics.completed", "M3", "c_obs_1", "done")
    app.state.depot.publish_envelope(
        "ScoringRouteEnvelope",
        "c_div",
        "EXAM_ELIGIBLE",
        "M4",
        ScoringRouteEnvelope(candidate_id="c_div", job_slug="ai-agent-engineer", total_balanced_score=88.0, route_decision=RouteDecision.EXAM_ELIGIBLE),
    )
    obs = client.get("/api/m10/observations").json()["observations"]
    assert len(obs) >= 3

    # 2. 样本充足调用 LLM 合成提案（未审批前不注入 EvolutionRulePort）
    syn = client.post("/api/m10/synthesize", json={"job_slug": "ai-agent-engineer", "min_samples": 3})
    assert syn.status_code == 200
    prop = syn.json()["proposals"][0]
    assert app.state.depot.get_active_evolution_rules("ai-agent-engineer", "M3_REVIEW_APPENDIX") == []

    # 3. 影子回测在 M9 优质标杆库命中 "SQLite" -> 红牌警告
    bt = client.post(f"/api/m10/proposals/{prop['proposal_id']}/backtest").json()
    assert bt["gold_false_positive_rate"] > 0.0
    assert bt["risk_flag"] == "RED_CARD_FP_RISK"

    # 4. 人工批准上线 -> 热注入 M0 EvolutionRulePort -> 一键回滚停用
    ap = client.post(f"/api/m10/proposals/{prop['proposal_id']}/approve", json={"approved_by": "owner"})
    assert ap.status_code == 200
    rule_id = ap.json()["rule_id"]
    active = app.state.depot.get_active_evolution_rules("ai-agent-engineer", "M3_REVIEW_APPENDIX")
    assert any(r.rule_id == rule_id for r in active)

    rb = client.post(f"/api/m10/rules/{rule_id}/rollback", json={"target_version": 0})
    assert rb.status_code == 200
    assert rb.json()["status"] == "ROLLED_BACK"
    assert app.state.depot.get_active_evolution_rules("ai-agent-engineer", "M3_REVIEW_APPENDIX") == []

    for sid in ("M10-DEMO-01", "M10-DEMO-02", "M10-DEMO-03"):
        assert client.post(f"/api/m10/demos/{sid}").status_code == 200


def test_m10_approve_rejects_duplicate_rejected_and_invalid_target_stage(tmp_path: Path) -> None:
    """回归：禁止重复批准 APPROVED、禁止批准 REJECTED 提案、非法 target_stage 返回 409 且不创建规则。"""
    app = create_app(
        AIHRSettings(db_path=tmp_path / "m10_guard.sqlite3", token_secret="sec_m10"),
        llm_gateway=_mock_synth_gateway(),
    )
    client = TestClient(app)
    store = app.state.m10_service.store

    # 1. 重复批准 APPROVED 提案被拒
    store.save_proposal(
        proposal_id="prp_once",
        job_slug="ai-agent-engineer",
        target_stage="M3_REVIEW_APPENDIX",
        title="一次性提案",
        judgment_guide="检查幂等",
        examples={},
        status="PASS_LOW_FP_RISK",
    )
    assert client.post("/api/m10/proposals/prp_once/approve", json={"approved_by": "owner"}).status_code == 200
    r_dup = client.post("/api/m10/proposals/prp_once/approve", json={"approved_by": "owner"})
    assert r_dup.status_code == 409
    assert len(app.state.m10_service.get_active_rules()) == 1

    # 2. 已驳回 REJECTED 提案不可再批准
    store.save_proposal(
        proposal_id="prp_rej",
        job_slug="ai-agent-engineer",
        target_stage="M3_REVIEW_APPENDIX",
        title="已驳回提案",
        judgment_guide="检查回放",
        examples={},
        status="PENDING_BACKTEST",
    )
    assert client.post("/api/m10/proposals/prp_rej/reject").status_code == 200
    r_rej = client.post("/api/m10/proposals/prp_rej/approve", json={"approved_by": "owner"})
    assert r_rej.status_code == 409

    # 3. 非法 target_stage 返回 409 且不写入规则表
    store.save_proposal(
        proposal_id="prp_bad_stage",
        job_slug="ai-agent-engineer",
        target_stage="M99_UNKNOWN_STAGE",
        title="非法阶段提案",
        judgment_guide="不应上线",
        examples={},
        status="PASS_LOW_FP_RISK",
    )
    r_bad = client.post("/api/m10/proposals/prp_bad_stage/approve", json={"approved_by": "owner"})
    assert r_bad.status_code == 409
    assert len(app.state.m10_service.get_active_rules()) == 1
