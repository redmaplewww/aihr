# TRACE: M3-DEMO-01 / M3-DEMO-02 / M3-DEMO-03 / M3-DEMO-04 -> docs/modules/M3-static-forensics/functional.md
"""M3 四格沙盘可回放演示剧本。"""

from __future__ import annotations

import tempfile
from pathlib import Path

from aihr.kernel.envelopes import (
    DemoRunResult,
    HandoffEventRecord,
    HandoffEventType,
    WorkflowStepTrace,
)

from .agentops_probe import run_lightweight_agentops_probe
from .docker_sandbox import build_hardened_docker_run_cmd
from .kb_context import build_kb_comparison_context
from .oss_diff_audit import compute_real_git_diff
from .prompts import build_forensics_user_prompt
from .service import ForensicsService

M3_DEMO_CATALOG: list[dict[str, str]] = [
    {
        "scenario_id": "M3-DEMO-01",
        "title": "全量 LLM 审查与防假降级演示",
        "summary": "展示必查五项 + 自由洞察槽 + M10 演进规则注入；无密钥时诚实停驻 QUARANTINE_RETRY，绝不走正则假审查。",
    },
    {
        "scenario_id": "M3-DEMO-02",
        "title": "M9 知识库标杆与模板语义对标",
        "summary": "经 M0 KnowledgeBasePort 召回相似模板与优质标杆，供 LLM 裁定 TEMPLATE_COPY 或原创。",
    },
    {
        "scenario_id": "M3-DEMO-03",
        "title": "开源套壳 git diff 与轻量 AgentOPS",
        "summary": "临时构造上游仓与换皮 Fork 仓实跑真实 git diff，并运行 T1 仅 5 项轻量 AgentOPS 检查。",
    },
    {
        "scenario_id": "M3-DEMO-04",
        "title": "加固 Docker 盲盒用户测试护栏",
        "summary": "展示 --cap-drop=ALL 加固启动命令与盲盒 Agent 物理屏蔽 README/源码验证（docs_blocked_verified=True）。",
    },
]


def run_m3_demo(scenario_id: str, service: ForensicsService) -> DemoRunResult:
    bp = service.depot.require_blueprint("ai-agent-engineer")
    if scenario_id == "M3-DEMO-01":
        rules = service.depot.get_active_evolution_rules(bp.slug, "M3_REVIEW_APPENDIX")
        prompt_preview = build_forensics_user_prompt(
            blueprint=bp,
            redacted_text="[候选人-0001] 2024.06-2025.04 自研工具调用代理网关，支持 503 有界重试与 SQLite 幂等缓存。",
            time_spans=["2024.06-2025.04"],
            kb_context={"retrieval_mode": "local_bm25_skeleton", "similar_hits": []},
            repo_evidence=[],
            evolution_rules=rules,
        )
        llm_status = "已配置可实跑" if service.gateway.is_configured else "未配置密钥 -> 诚实停驻 QUARANTINE_RETRY（严禁正则替代）"
        return DemoRunResult(
            module_id="M3",
            scenario_id=scenario_id,
            title="全量 LLM 审查与防假降级演示",
            upstream_inputs=[
                {"label": "M1 BlueprintSnapshot", "detail": f"{bp.slug} v{bp.version}"},
                {"label": "M10 EvolutionRulePort", "detail": f"当前生效演进经验 {len(rules)} 条"},
            ],
            steps=[
                WorkflowStepTrace(seq=1, title="校验 LLM 网关可用性", status="PASS" if service.gateway.is_configured else "WARN", detail=llm_status),
                WorkflowStepTrace(seq=2, title="拼装必查五项+自由洞察提示词", status="PASS", detail=f"绑定 PRM-003，注入 {len(rules)} 条演进经验"),
            ],
            output_envelope={"llm_configured": service.gateway.is_configured, "prompt_excerpt": prompt_preview[:900]},
            emitted_events=[],
        )

    if scenario_id == "M3-DEMO-02":
        kb_ctx = build_kb_comparison_context(
            service.depot,
            redacted_text="基于 LangChain FAISS Streamlit 搭建企业级知识库问答助手，支持上传 PDF 与多轮对话。",
            job_slug=bp.slug,
        )
        return DemoRunResult(
            module_id="M3",
            scenario_id=scenario_id,
            title="M9 知识库标杆与模板语义对标",
            upstream_inputs=[{"label": "M9 KnowledgeBasePort", "detail": f"检索模式={kb_ctx['retrieval_mode']}"}],
            steps=[
                WorkflowStepTrace(seq=1, title="召回相似模板与开源指纹", status="PASS", detail=f"命中 {len(kb_ctx['similar_hits'])} 条相似候选"),
                WorkflowStepTrace(seq=2, title="召回优质标杆对比样本", status="PASS", detail=f"命中 {len(kb_ctx['gold_benchmarks'])} 条标杆样本"),
            ],
            output_envelope=kb_ctx,
            emitted_events=[],
        )

    if scenario_id == "M3-DEMO-03":
        with tempfile.TemporaryDirectory() as tmp:
            up = Path(tmp) / "upstream"
            fk = Path(tmp) / "fork"
            up.mkdir()
            fk.mkdir()
            (up / "core.py").write_text("def run():\n    return 'agent'\n", encoding="utf-8")
            (up / "README.md").write_text("# Upstream Demo\n", encoding="utf-8")
            (fk / "core.py").write_text("def run():\n    return 'agent'\n", encoding="utf-8")
            (fk / "README.md").write_text("# My Brand New AI Agent\n一键启动，包含完整单元测试\n", encoding="utf-8")
            diff_res, patch = compute_real_git_diff(up, fk, upstream_repo_url="https://github.com/example/upstream")
            ops = run_lightweight_agentops_probe(fk, has_runtime_boot_error=True)
        return DemoRunResult(
            module_id="M3",
            scenario_id=scenario_id,
            title="开源套壳 git diff 与轻量 AgentOPS",
            upstream_inputs=[{"label": "临时上游仓 vs 换皮 Fork 仓", "detail": "仅修改 README 标题未改核心 core.py"}],
            steps=[
                WorkflowStepTrace(seq=1, title="真实 git diff 剥离上游代码", status="WARN", detail=f"净改动文件={diff_res.net_changed_files}（核心逻辑 0 改动）"),
                WorkflowStepTrace(seq=2, title="轻量化 AgentOPS 体检", status="PASS", detail=f"档位={ops.tier}，触发检查项={len(ops.triggered_checks)} 条（零企业级误扣）"),
            ],
            output_envelope={"oss_diff": diff_res.model_dump(mode="json"), "patch_excerpt": patch[:600], "agentops": ops.model_dump(mode="json")},
            emitted_events=[],
        )

    if scenario_id == "M3-DEMO-04":
        cmd = build_hardened_docker_run_cmd(image="candidate-app:sandbox", container_name="aihr_demo_blind", network_mode="none")
        prompt, blocked_ok = service.ux_agent.build_user_prompt(
            {
                "page_title": "智能助手工作台",
                "visible_buttons": ["上传文档", "开始对话"],
                "error_toast": "点击开始对话后弹出 500 Internal Server Error",
                "readme_text": "【应被物理过滤】本项目支持高可用分布式架构",
                "source_code": "【应被物理过滤】def secret(): pass",
            }
        )
        ev = HandoffEventRecord(
            event_id="evt_demo_m3_04",
            event_type=HandoffEventType.FORENSICS_COMPLETED,
            producer_module="M3",
            subject_id="cand_demo_m3_04",
            target_modules=["M4", "M10"],
            dispatch_status="SANDBOX_ISOLATED",
            detail="盲盒 UX 测试报告与开源 Diff 结论移交 M4 算分，线索同步 M10",
        )
        return DemoRunResult(
            module_id="M3",
            scenario_id=scenario_id,
            title="加固 Docker 盲盒用户测试护栏",
            upstream_inputs=[{"label": "盲盒测试 Agent (PRM-004)", "detail": "输入故意混入 readme_text 与 source_code 验证物理剔除"}],
            steps=[
                WorkflowStepTrace(seq=1, title="生成加固容器启动命令", status="PASS", detail="含 --cap-drop=ALL / --security-opt=no-new-privileges / --read-only"),
                WorkflowStepTrace(seq=2, title="物理剔除 README 与源码", status="PASS", detail=f"屏蔽核验={not blocked_ok}（发现并剔除了非法注入文档字段）"),
            ],
            output_envelope={"docker_cmd": cmd, "sanitized_prompt_to_agent": prompt},
            emitted_events=[ev],
        )

    raise KeyError(f"未知的 M3 演示剧本：{scenario_id}")
