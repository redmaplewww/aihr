# TRACE: M9-TC-01 / M9-TC-02 / M9-TC-03 / M9-TC-04 -> docs/modules/M9-knowledge-hub/implementation.md
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from aihr.app import create_app
from aihr.config import AIHRSettings


def _make_client(tmp_path: Path) -> tuple[TestClient, object]:
    app = create_app(AIHRSettings(db_path=tmp_path / "m9.sqlite3", token_secret="sec_m9"))
    return TestClient(app), app


def test_m9_tc_01_six_asset_types_and_pii_422_rejection(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)
    r_bad = client.post(
        "/api/m9/documents",
        json={
            "asset_type": "FREEFORM_INTEL",
            "title": "含隐私情报",
            "content_text": "联系手机 13800138000，不能直接入库",
        },
    )
    assert r_bad.status_code == 422

    r_ok = client.post(
        "/api/m9/documents",
        json={
            "asset_type": "FREEFORM_INTEL",
            "title": "脱敏团队情报",
            "content_text": "自研 CLI 工具哪怕简单，只要提交记录连续自然就值得提权。",
            "tags": ["经验"],
        },
    )
    assert r_ok.status_code == 200
    assert client.post("/api/m9/demos/M9-DEMO-01").status_code == 200


def test_m9_tc_02_hybrid_retrieval_via_m0_port(tmp_path: Path) -> None:
    client, app = _make_client(tmp_path)
    res = app.state.depot.query_knowledge(
        "使用 MetaGPT Planner Coder Reviewer 构建多 Agent 写代码平台",
        top_k=5,
    )
    assert res.retrieval_mode == "local_bm25_skeleton"
    assert res.hits
    assert any("MetaGPT" in h.upstream_repo_url for h in res.hits)

    gold = app.state.depot.query_knowledge(
        "SQLite 幂等键 故障回放",
        asset_types=["GOLD_BENCHMARK_RESUME"],
        top_k=3,
    )
    assert gold.hits
    assert client.post("/api/m9/demos/M9-DEMO-02").status_code == 200


def test_m9_tc_03_m2_auto_index_and_gold_promotion(tmp_path: Path) -> None:
    client, app = _make_client(tmp_path)
    raw = "姓名：林可\n邮箱：linke@example.com\n2023.02 - 2025.05 自研 SQLite 幂等工具网关与测试集".encode("utf-8")
    r_imp = client.post("/api/m2/import", data={"job_slug": "ai-agent-engineer"}, files={"file": ("linke.md", raw)})
    cid = r_imp.json()["items"][0]["candidate_id"]

    # M2 emit resume.parsed 应已自动索引进 M9
    docs = client.get("/api/m9/documents", params={"asset_type": "CANDIDATE_RESUME"}).json()["documents"]
    assert any(d["doc_id"] == f"kb_res_{cid}" for d in docs)
    assert "linke@example.com" not in next(d["content_text"] for d in docs if d["doc_id"] == f"kb_res_{cid}")

    r_pro = client.post(f"/api/m9/benchmarks/promote/{cid}", json={"note": "工程扎实"})
    assert r_pro.status_code == 200
    assert r_pro.json()["asset_type"] == "GOLD_BENCHMARK_RESUME"
    assert client.post("/api/m9/demos/M9-DEMO-03").status_code == 200


def test_m9_tc_04_clusters(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)
    clu = client.get("/api/m9/clusters")
    assert clu.status_code == 200
    assert clu.json()["count"] >= 1


def test_m9_on_rule_published_ignores_non_active_rules(tmp_path: Path) -> None:
    """回归：仅 ACTIVE 演进规则同步入 M9 知识库，ROLLED_BACK/DISABLED 规则不写入“已批准演进经验”。"""
    from aihr.kernel.envelopes import EvolutionRuleEnvelope, HandoffEventType

    client, app = _make_client(tmp_path)
    active_rule = EvolutionRuleEnvelope(
        rule_id="rule_m9_test",
        version=1,
        job_slug="ai-agent-engineer",
        title="核验幂等与回放",
        judgment_guide="优先关注真实故障回放集",
        status="ACTIVE",
        approved_by="owner",
    )
    app.state.depot.publish_envelope("EvolutionRuleEnvelope", active_rule.rule_id, "ACTIVE", "M10", active_rule, version=1)
    app.state.handoff_bus.emit(HandoffEventType.EVOLUTION_RULE_PUBLISHED, "M10", active_rule.rule_id, "approved")

    docs_after_active = client.get("/api/m9/documents", params={"asset_type": "FREEFORM_INTEL"}).json()["documents"]
    assert any(d["doc_id"] == "kb_rule_rule_m9_test_v1" for d in docs_after_active)

    revoked_rule = active_rule.model_copy(update={"version": 2, "status": "ROLLED_BACK"})
    app.state.depot.publish_envelope("EvolutionRuleEnvelope", revoked_rule.rule_id, "ROLLED_BACK", "M10", revoked_rule, version=2)
    app.state.handoff_bus.emit(HandoffEventType.EVOLUTION_RULE_PUBLISHED, "M10", revoked_rule.rule_id, "rolled_back")

    disabled_rule = active_rule.model_copy(update={"version": 3, "status": "DISABLED"})
    app.state.depot.publish_envelope("EvolutionRuleEnvelope", disabled_rule.rule_id, "DISABLED", "M10", disabled_rule, version=3)
    app.state.handoff_bus.emit(HandoffEventType.EVOLUTION_RULE_PUBLISHED, "M10", disabled_rule.rule_id, "disabled")

    docs_after_revoke = client.get("/api/m9/documents", params={"asset_type": "FREEFORM_INTEL"}).json()["documents"]
    doc_ids = {d["doc_id"] for d in docs_after_revoke}
    assert "kb_rule_rule_m9_test_v2" not in doc_ids
    assert "kb_rule_rule_m9_test_v3" not in doc_ids
