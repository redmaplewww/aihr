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
    (fk / "README.md").write_text(
        "# Brand New Fork\n一键启动 完整测试\n联系方式 leak_author@private.org 13912345678 sk-TestHardcodedSecretKey1234567890\n",
        encoding="utf-8",
    )

    diff_res, patch = compute_real_git_diff(up, fk, upstream_repo_url="https://github.com/example/up")
    assert diff_res.net_changed_files == 1
    assert "Brand New Fork" in patch
    assert "leak_author@private.org" not in patch
    assert "13912345678" not in patch
    assert "sk-TestHardcodedSecretKey1234567890" not in patch
    assert "[REDACTED_SECRET_KEY]" in patch

    # T1 轻量 AgentOPS 严格只有 5 项检查，且在原盘仍能检出硬编码密钥 OPS-01
    ops = run_lightweight_agentops_probe(fk, has_runtime_boot_error=True)
    assert ops.tier in {"T0", "T1"}
    assert len(ops.triggered_checks) == 5
    assert any(c["check_id"] == "OPS-01" and c["passed"] is False for c in ops.triggered_checks)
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


def test_m3_tc_07_mirror_clone_zero_pii_git_log_washed_oss_diff_and_bg_alignment(tmp_path: Path) -> None:
    import subprocess
    from aihr.modules.m7_redblue_interview.planner import assemble_four_source_ammo

    mirror = tmp_path / "git_mirror"
    up_repo = mirror / "FoundationAgents" / "MetaGPT"
    washed_repo = mirror / "frauduser" / "star-agent-pro"
    up_repo.mkdir(parents=True)
    washed_repo.mkdir(parents=True)

    # 1. 初始化真实上游开源库 Git 仓
    (up_repo / "metagpt" / "roles").mkdir(parents=True)
    (up_repo / "metagpt" / "roles" / "coder.py").write_text(
        "class CoderRole:\n" + "\n".join(f"    step_{i} = {i}" for i in range(240)) + "\n",
        encoding="utf-8",
    )
    (up_repo / "metagpt" / "team.py").write_text(
        "class SoftwareTeam:\n" + "\n".join(f"    slot_{i} = {i}" for i in range(220)) + "\n",
        encoding="utf-8",
    )
    (up_repo / "README.md").write_text("# MetaGPT Upstream\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(up_repo), "init"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(up_repo), "add", "."], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(up_repo), "-c", "user.name=UpstreamDev", "-c", "user.email=up@oss.org", "commit", "-m", "upstream release"],
        check=True,
        capture_output=True,
    )

    # 2. 构造删掉 .git 重新单次突击上传的“非 Fork 洗白换皮仓”（仅改 README，保留核心目录与代码）
    (washed_repo / "metagpt" / "roles").mkdir(parents=True)
    (washed_repo / "metagpt" / "roles" / "coder.py").write_text(
        (up_repo / "metagpt" / "roles" / "coder.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (washed_repo / "metagpt" / "team.py").write_text(
        (up_repo / "metagpt" / "team.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (washed_repo / "README.md").write_text("# 星河千卡分布式多智能体中台\n历时半年独立从零自研，支持 100% 单元测试\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(washed_repo), "init"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(washed_repo), "add", "."], check=True, capture_output=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(washed_repo),
            "-c",
            "user.name=RealFraudName",
            "-c",
            "user.email=secret_pii_leak@private.com",
            "commit",
            "-m",
            "init upload contact secret_pii_leak@private.com",
        ],
        check=True,
        capture_output=True,
    )

    llm_out = {
        "mandatory_five_reviews": {
            "metric_plausibility": {"verdict": "严重夸大", "score": 28, "evidence_quote": "支撑 8000 QPS", "reasoning": "行政实习场景无此流量"},
            "engineering_ownership": {"verdict": "高度存疑", "score": 25, "evidence_quote": "独立从零主导重构", "reasoning": "单次提交搬运上游"},
            "timeline_consistency": {"verdict": "冲突", "score": 30, "evidence_quote": "历时半年持续迭代", "reasoning": "Git 仅 1 次突击提交"},
            "template_and_similarity": {"label": "TEMPLATE_COPY", "score": 20, "evidence_quote": "星河千卡分布式多智能体中台", "reasoning": "目录骨架完全命中 MetaGPT"},
            "role_depth_alignment": {"verdict": "角色错位", "score": 35, "evidence_quote": "2个月IT行政实习", "reasoning": "资历与主导核心中台声明不符"},
        },
        "background_project_alignment": {
            "overall_verdict": "OVERSTATED_SCOPE",
            "score": 24,
            "career_stage_vs_role": "2 个月非核心行政实习与独立主导千卡分布式中台拍板权严重错位",
            "business_soil_vs_tech_metrics": "30 人传统贸易公司内部办公场景不可能产生 8000 QPS 多 Agent 集群负载",
            "timeline_and_git_calendar": "简历宣称半年迭代，客观 Git 历史仅 1 次 460+ 行突击提交",
            "skill_trajectory_continuity": "前序无任何后端工程铺垫，出现断层式重型架构声明",
            "evidence_quote": "2个月IT行政实习",
            "reasoning": "资历权限、业务流量基建与 Git 单次突击提交三重失真",
            "m6_custom_probe_question": "在 30 人公司办公环境下，为什么没有采用单机 SQLite/FastAPI 而要上分布式集群？",
        },
        "repo_verdicts": [
            {
                "repo_url": "https://github.com/frauduser/star-agent-pro",
                "originality_tier": "OSS_COSMETIC_FORK",
                "llm_contribution_assessment": "剥离 MetaGPT 上游代码后仅修改 README 标题，核心 roles/team 零改动且仅 1 次突击提交。",
            },
            {
                "repo_url": "https://github.com/example/dead-uncloned-repo",
                "originality_tier": "ORIGINAL_FULL_PROJECT",
                "llm_contribution_assessment": "即使模型误报原创，未拉取成功的空链接也必须被客观护栏拦回 NO_PUBLIC_REPO。",
            },
        ],
        "open_ended_insights": [],
        "kb_verdict": "TEMPLATE_COPY",
        "dimension_assessments": [
            {"dim_id": "dim_system_design", "raw_level": 2, "evidence_quote": "独立从零主导重构", "reasoning": "仅文本声称"},
            {"dim_id": "dim_repo_originality", "raw_level": 3, "evidence_quote": "星河千卡分布式多智能体中台", "reasoning": "测试护栏压制"},
        ],
        "initial_hypotheses": [],
        "observation_candidates": [],
        "primary_project_title": "星河千卡分布式多智能体中台",
    }

    app = create_app(
        AIHRSettings(
            db_path=tmp_path / "m3_mirror.sqlite3",
            token_secret="sec_m3_m",
            repo_mirror_root=mirror,
            enable_remote_git_clone=False,
        ),
        llm_gateway=_mock_gateway(llm_out),
    )

    # 故意把核心项目放在 1300 字填充内容之后，验证不再因 [:1200] 截断漏检！
    padding = "日常协助整理办公电脑资产、打印机驱动维护与基础表格统计工作。\n" * 48
    long_resume = (
        f"2024.07 - 2024.09 某 30 人贸易公司 2个月IT行政实习\n{padding}\n"
        "核心项目：星河千卡分布式多智能体中台（历时半年持续迭代，独立从零主导重构，支撑 8000 QPS）\n"
        "仓库：https://github.com/frauduser/star-agent-pro 与 https://github.com/example/dead-uncloned-repo\n"
    )
    app.state.depot.publish_envelope(
        "ParsedResumeEnvelope",
        "cand_washed",
        "OK",
        "M2",
        ParsedResumeEnvelope(
            candidate_id="cand_washed",
            job_slug="ai-agent-engineer",
            source_sha256="sha_washed",
            source_filename="washed.md",
            blind_eval_view=BlindEvalViewData(
                redacted_text=long_resume,
                time_spans=["2024.07 - 2024.09"],
                repo_urls=[
                    "https://github.com/frauduser/star-agent-pro",
                    "https://github.com/example/dead-uncloned-repo",
                ],
                background_cues=["2024.07 - 2024.09 某 30 人贸易公司 2个月IT行政实习"],
            ),
        ),
    )

    ledger = app.state.m3_service.inspect_candidate("cand_washed", emit_event=True)
    assert ledger.analysis_mode == "LLM_FULL_REVIEW"
    # 严守 BND-002：Git 作者明文邮箱/姓名绝不泄漏进查假信封
    dumped = ledger.model_dump_json()
    assert "secret_pii_leak@private.com" not in dumped
    assert "RealFraudName" not in dumped

    # 验证非 Fork 洗白仓通过目录树指纹自动匹配 MetaGPT 上游并完成真实 git diff + LLM 回写
    aud_washed = next(a for a in ledger.repo_audits if "star-agent-pro" in a.repo_url)
    assert aud_washed.originality_tier.value == "OSS_COSMETIC_FORK"
    assert aud_washed.oss_upstream_diff is not None
    assert "MetaGPT" in aud_washed.oss_upstream_diff.upstream_repo
    assert aud_washed.oss_upstream_diff.net_changed_files == 1
    assert "README" in aud_washed.oss_upstream_diff.llm_contribution_assessment
    assert aud_washed.git_forensics["commit_count"] == 1
    assert aud_washed.git_forensics["bulk_dump_suspected"] is True

    # 验证未拉取成功的空链接绝不假冒 ORIGINAL_FULL_PROJECT 骗加分，且 AgentOPS 为 UNVERIFIED 0 分
    aud_dead = next(a for a in ledger.repo_audits if "dead-uncloned-repo" in a.repo_url)
    assert aud_dead.originality_tier.value == "NO_PUBLIC_REPO"
    assert aud_dead.agentops_tier_and_checks is not None
    assert aud_dead.agentops_tier_and_checks.tier == "UNVERIFIED"
    assert aud_dead.agentops_tier_and_checks.score == 0.0

    # 验证 M4 联动：套壳 + 突击提交 + 背景越级错位 -> 压低真实度分流进灰区复核（绝不白加 +8 原创分）
    route = app.state.depot.get_scoring_route("cand_washed")
    assert route is not None
    assert not any(adj.code.startswith("ORIGINAL") for adj in route.adjustments)
    assert any(adj.code.startswith("OSS_FORK") for adj in route.adjustments)
    assert any(adj.code.startswith("BG_ALIGN") for adj in route.adjustments)
    orig_dim = next(d for d in route.dimension_scores if d.dim_id == "dim_repo_originality")
    assert orig_dim.effective_level <= 1

    # 验证 M7 四源底案自动装配了背景错位锚点与 Git 演进异常锚点
    ammo = assemble_four_source_ammo(ledger, None)
    anchor_ids = {a["anchor_id"] for a in ammo["anchors"]}
    assert "M3_BG_ALIGN" in anchor_ids
    assert "M3_GIT_1" in anchor_ids
    assert "M3_DIFF_1" in anchor_ids
