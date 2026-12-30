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


def test_m9_tc_05_directory_tree_key_paths_detect_renamed_oss_wrapper(tmp_path: Path) -> None:
    _client, app = _make_client(tmp_path)
    # 候选人把项目名字和简介全部换壳改名，零出现 MetaGPT/Planner/Coder 字样，但目录树保留了上游骨架路径
    res = app.state.depot.query_knowledge(
        "星河企业级全自动智能体研发底座 REPO_TREE: README.md metagpt/roles/architect.py metagpt/team.py app.py",
        asset_types=["TEMPLATE_AND_OSS_FINGERPRINT"],
        top_k=5,
    )
    assert res.hits
    assert any("FoundationAgents/MetaGPT" in h.upstream_repo_url for h in res.hits)
