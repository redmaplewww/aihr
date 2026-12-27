# TRACE: M1-FN-01 / M1-DES-01 / M1-IMPL-01 / M1-DEMO-01 -> docs/modules/M1-blueprint-gates/functional.md
"""内置 AI Agent 研发工程师默认岗位蓝图快照（六维防失衡 + 18 分钟轻量笔试）。"""

from __future__ import annotations

import os

from aihr.kernel.envelopes import BlueprintSnapshot, InterviewFocusPolicy, RubricDimension


def build_default_ai_agent_blueprint() -> BlueprintSnapshot:
    """构造可随时被替换或升级版本的 ai-agent-engineer 默认 v1 岗位标准。"""
    env_outbound = os.environ.get("AIHR_OUTBOUND_MODE", "").strip().upper()
    outbound_mode = env_outbound if env_outbound in ("FULL_AUTO", "APPROVAL_GATE") else "APPROVAL_GATE"
    return BlueprintSnapshot(
        slug="ai-agent-engineer",
        title="AI Agent 研发工程师",
        department="智能产品与研发中心",
        summary="负责真实可用的多步工具调用 Agent 工程落地、评测体系与线上稳定性治理；重真实自研项目与工程排障。",
        rubric_dimensions=[
            RubricDimension(
                dim_id="dim_system_design",
                title="系统架构与工程落地",
                weight=0.25,
                anchors={
                    "0": "未体现任何真实系统或工程模块设计",
                    "1": "仅调用现成 Demo 接口或跟随教程跑通",
                    "2": "能拆解状态机、重试、幂等或工具编排等核心边界",
                    "3": "有可核验的线上/完整自研架构与明确权衡取舍",
                },
            ),
            RubricDimension(
                dim_id="dim_repo_originality",
                title="开源贡献与原创度",
                weight=0.20,
                anchors={
                    "0": "核实为纯套壳/搬运且无本人净改动",
                    "1": "轻度修改文档或配置参数",
                    "2": "个人真实自研 Toy 小工具或开源库有效功能改动",
                    "3": "结构完整的原创项目或实质性上游贡献",
                },
            ),
            RubricDimension(
                dim_id="dim_product_ux",
                title="产品体验与盲盒实测",
                weight=0.15,
                anchors={
                    "0": "产品无法启动或核心路径完全中断",
                    "1": "勉强启动但交互动线混乱、缺乏容错",
                    "2": "主流程完整可用，常见异常有明确提示",
                    "3": "盲盒用户无需看文档即可顺畅走通并有良好体验",
                },
            ),
            RubricDimension(
                dim_id="dim_agent_ops",
                title="AgentOPS 与工程卫生",
                weight=0.15,
                anchors={
                    "0": "存在明文密钥或危险硬编码执行路径",
                    "1": "缺少基础配置说明或最小自测",
                    "2": "按规模档位完成必要安全/容错/可观测配置",
                    "3": "文档与实测行为一致，具备清晰边界与回退机制",
                },
            ),
            RubricDimension(
                dim_id="dim_llm_forensics",
                title="简历真实度与自洽性",
                weight=0.15,
                anchors={
                    "0": "存在明显时空矛盾或核心数据无法自洽",
                    "1": "多处夸大表述或模板化包装痕迹较重",
                    "2": "细节基本自洽，具备真实亲历感",
                    "3": "工程因果链扎实，指标/踩坑/取舍高度可信",
                },
            ),
            RubricDimension(
                dim_id="dim_growth_signal",
                title="学习潜力与问题洞察",
                weight=0.10,
                anchors={
                    "0": "缺乏自主探索与问题复盘信号",
                    "1": "常规技能罗列，缺少针对性思考",
                    "2": "体现清晰的痛点定位与持续迭代记录",
                    "3": "能在有限资源下给出独到方案与自我纠偏证据",
                },
            ),
        ],
        tech_release_catalog={
            "LangGraph": "2024-01",
            "MCP": "2024-11",
            "OpenAI Responses API": "2025-03",
            "Claude Code": "2025-02",
            "GPT-4o": "2024-05",
            "DeepSeek-R1": "2025-01",
            "vLLM": "2023-06",
            "FastAPI": "2018-12",
        },
        template_skeletons=[
            "基于LangChain+FAISS+Streamlit的智能知识库问答助手",
            "多Agent协作代码生成与自动测试平台（Planner/Coder/Reviewer）",
            "企业级RAG客服机器人，支持文档上传、向量检索与多轮对话",
            "基于Dify工作流搭建的自动化数据分析与报告生成助手",
        ],
        hard_requirements=[
            "具备 Python 或 TypeScript 实际后端/Agent 开发能力",
            "能独立完成 45 分钟迷你 Agent 项目搭建与实战场景问答",
        ],
        thresholds={
            "pass_cap": 65.0,
            "gray_auth": 60.0,
            "exam_pass": 60.0,
            "max_dim_weight": 0.25,
        },
        outbound_mode=outbound_mode,
        exam_cartridge_id="ai-agent-project-challenge-v2",
        exam_duration_minutes=45,
        interview_playbook_id="ai-agent-holistic-freeflow-v2",
        interview_focus_policy=InterviewFocusPolicy(
            warn_limit=1,
            critical_limit=3,
            auto_submit_on_critical=False,
        ),
        version=1,
    )
