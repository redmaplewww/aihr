# TRACE: M3-TC-01..06 -> docs/modules/M3-static-forensics/implementation.md
from __future__ import annotations

import json
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from aihr.app import create_app
from aihr.config import AIHRSettings
from aihr.kernel.envelopes import BlindEvalViewData, EvolutionRuleEnvelope, ParsedResumeEnvelope
from aihr.kernel.llm_gateway import OpenAICompatibleGateway
from aihr.modules.m3_static_forensics.agentops_probe import run_lightweight_agentops_probe
from aihr.modules.m3_static_forensics.docker_sandbox import build_hardened_docker_run_cmd
from aihr.modules.m3_static_forensics.oss_diff_audit import compute_real_git_diff
from aihr.modules.m3_static_forensics.repo_collector import LocalRepoSnapshot


def _mock_gateway(payload: dict, *, status_code: int = 200) -> OpenAICompatibleGateway:
    def handler(_request: httpx.Request) -> httpx.Response:
        if status_code != 200:
            return httpx.Response(status_code=status_code, json={"error": "upstream unavailable"})
        return httpx.Response(
            status_code=200,
            json={"choices": [{"message": {"content": json.dumps(payload, ensure_ascii=False)}}]},
        )

    return OpenAICompatibleGateway(
        api_key="test-key",
        model="test-model",
        transport=httpx.MockTransport(handler),
    )


def _seed_parsed(app: object, cid: str = "cand_m3_01", status: str = "OK") -> None:
    app.state.depot.publish_envelope(
        "ParsedResumeEnvelope",
        cid,
        status,
        "M2",
        ParsedResumeEnvelope(
            candidate_id=cid,
            job_slug="ai-agent-engineer",
            source_sha256="abc123",
            source_filename="r.md",
            parse_status=status,  # type: ignore[arg-type]
            quarantine_reason="broken" if status != "OK" else "",
            blind_eval_view=BlindEvalViewData(
                redacted_text="2024.01 - 2025.05 自研多工具 Agent 网关，支持 503 有界重试与 SQLite 幂等缓存。",
                time_spans=["2024.01 - 2025.05"],
                repo_urls=[],
            ),
        ),
    )


def test_m3_tc_01_quarantine_409_and_no_regex_fallback_on_503(tmp_path: Path) -> None:
    app = create_app(
        AIHRSettings(db_path=tmp_path / "m3.sqlite3", token_secret="sec_m3"),
        llm_gateway=_mock_gateway({}, status_code=503),
    )
    client = TestClient(app)

    _seed_parsed(app, "cand_bad", status="QUARANTINE_RETRY")
    assert client.post("/api/m3/inspect/cand_bad").status_code == 409

    _seed_parsed(app, "cand_503", status="OK")
    r = client.post("/api/m3/inspect/cand_503")
    assert r.status_code == 200
    body = r.json()
    assert body["analysis_mode"] == "QUARANTINE_RETRY"
    assert "quarantine_reason" in body["mandatory_five_reviews"]


def test_m3_tc_02_and_03_full_llm_insights_rule_injection_and_kb(tmp_path: Path) -> None:
    llm_out = {
        "mandatory_five_reviews": {
            "metric_plausibility": {"verdict": "合理", "score": 82, "evidence_quote": "503 有界重试", "reasoning": "符合工程现实"},
            "engineering_ownership": {"verdict": "扎实", "score": 85, "evidence_quote": "SQLite 幂等缓存", "reasoning": "有明确组件"},
            "timeline_consistency": {"verdict": "自洽", "score": 90, "evidence_quote": "2024.01 - 2025.05", "reasoning": "时间合理"},
            "template_and_similarity": {"label": "COMMON_STACK_ORIGINAL", "score": 84, "evidence_quote": "自研多工具 Agent 网关", "reasoning": "非模板套壳"},
            "role_depth_alignment": {"verdict": "匹配", "score": 86, "evidence_quote": "多工具 Agent", "reasoning": "贴合岗位"},
        },
        "open_ended_insights": [{"title": "注重幂等恢复", "polarity": "POSITIVE", "detail": "关注 503 重试边界", "evidence_quote": "SQLite 幂等缓存"}],
        "kb_verdict": "COMMON_STACK_ORIGINAL",
        "dimension_assessments": [{"dim_id": "dim_system_design", "raw_level": 3, "evidence_quote": "SQLite 幂等缓存", "reasoning": "扎实"}],
        "initial_hypotheses": [{"hypothesis_id": "H1", "topic": "幂等锁", "claim": "SQLite 幂等缓存", "suspicion": "并发竞争", "probe_angle": "事务隔离"}],
        "observation_candidates": [{"signal_type": "HIDDEN_GEM", "summary": "候选人主动描述 503 边界", "evidence": "503 有界重试"}],
        "primary_project_title": "多工具 Agent 网关",
    }
    app = create_app(
        AIHRSettings(db_path=tmp_path / "m3_ok.sqlite3", token_secret="sec_m3"),
        llm_gateway=_mock_gateway(llm_out),
    )
    # 注入一条 M10 生效演进规则，验证 M3 确实消费并记录
    app.state.depot.register_evolution_rule_port(
        lambda job, stage: [
            EvolutionRuleEnvelope(
                rule_id="rule_evo_test",
                version=1,
                job_slug="ai-agent-engineer",
                target_stage="M3_REVIEW_APPENDIX",
                title="关注故障回放集",
                judgment_guide="优先肯定真实故障回放集",
                approved_by="admin",
            )
        ]
    )
    _seed_parsed(app, "cand_ok", status="OK")
    ledger = app.state.m3_service.inspect_candidate("cand_ok", emit_event=False)
    assert ledger.analysis_mode == "LLM_FULL_REVIEW"
    assert "rule_evo_test" in ledger.applied_evolution_rule_ids
    assert ledger.open_ended_insights
    assert ledger.observation_candidates
    assert ledger.kb_similarity_and_benchmark["verdict"] == "COMMON_STACK_ORIGINAL"


def test_m3_tc_04_05_06_real_git_diff_agentops_and_blind_docker_guard(tmp_path: Path) -> None:
    # 构造真实上游开源库与换皮 Fork 库
    up = tmp_path / "upstream"
    fk = tmp_path / "fork"
    up.mkdir()
    fk.mkdir()
    (up / "agent.py").write_text("def run(): return 1\n", encoding="utf-8")
    (up / "README.md").write_text("# Upstream\n", encoding="utf-8")
    (fk / "agent.py").write_text("def run(): return 1\n", encoding="utf-8")
    (fk / "README.md").write_text("# Brand New Fork\n一键启动 完整测试\n", encoding="utf-8")

    diff_res, patch = compute_real_git_diff(up, fk, upstream_repo_url="https://github.com/example/up")
    assert diff_res.net_changed_files == 1
    assert "Brand New Fork" in patch

    # T1 轻量 AgentOPS 严格只有 5 项检查
    ops = run_lightweight_agentops_probe(fk, has_runtime_boot_error=True)
    assert ops.tier in {"T0", "T1"}
    assert len(ops.triggered_checks) == 5
    assert ops.readme_vs_runtime_gaps

    # 加固 Docker 启动参数校验
    cmd = build_hardened_docker_run_cmd(image="cand:latest", container_name="aihr_t")
    assert "--cap-drop=ALL" in cmd
    assert "--security-opt=no-new-privileges" in cmd

    # 盲盒 UX 测试 Agent 严禁接收 README/源码
    app = create_app(AIHRSettings(db_path=tmp_path / "m3_d.sqlite3", token_secret="sec_m3"))
    prompt, clean = app.state.m3_service.ux_agent.build_user_prompt(
        {"page_title": "App", "readme_text": "SECRET_README", "source_code": "SECRET_CODE"}
    )
    assert clean is False
    assert "SECRET_README" not in prompt
    assert "SECRET_CODE" not in prompt

    client = TestClient(app)
    for sid in ("M3-DEMO-01", "M3-DEMO-02", "M3-DEMO-03", "M3-DEMO-04"):
        assert client.post(f"/api/m3/demos/{sid}").status_code == 200
    assert isinstance(LocalRepoSnapshot(repo_url="").repo_url, str)
