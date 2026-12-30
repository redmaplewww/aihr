# TRACE: M9-FN-01 / M9-DES-01 / M9-IMPL-01 / M9-DEMO-01 -> docs/modules/M9-knowledge-hub/functional.md
"""M9 招聘全景知识库默认种子（零 PII）：技术栈节点、常见培训班模板、热门开源指纹与示例标杆。"""

from __future__ import annotations

from aihr.kernel.envelopes import KnowledgeAssetType

BUILTIN_KB_DOCUMENTS: list[dict[str, object]] = [
    {
        "doc_id": "kb_seed_tech_langgraph",
        "asset_type": KnowledgeAssetType.TECH_STACK_GRAPH.value,
        "job_slug": "ai-agent-engineer",
        "title": "LangGraph / MCP / Responses API 技术演进节点",
        "content_text": "LangGraph 2024-01 发布；Model Context Protocol (MCP) 2024-11 开源发布；DeepSeek-R1 2025-01 发布；OpenAI Responses API 2025-03 发布；Claude Code 2025-02 推出。若简历声称在发布前半年已主导生产级落地，应由 LLM 重点核查时间自洽性。",
        "tags": ["技术栈时间线", "时空核验"],
        "tech_stack": ["LangGraph", "MCP", "DeepSeek-R1", "OpenAI Responses API"],
        "source_ref": "builtin_seed",
    },
    {
        "doc_id": "kb_seed_tpl_rag_chatbot",
        "asset_type": KnowledgeAssetType.TEMPLATE_AND_OSS_FINGERPRINT.value,
        "job_slug": "ai-agent-engineer",
        "title": "常见培训班模板：LangChain + FAISS + Streamlit 知识库问答助手",
        "content_text": "典型骨架：文档上传切片、RecursiveCharacterTextSplitter、FAISS 向量库检索、Streamlit 聊天界面、支持 PDF 问答与多轮对话记忆，常宣称准确率提升至 95% 或响应延迟降低 60%，缺乏评估集与失败兜底描述。",
        "tags": ["培训班模板", "换壳识别"],
        "tech_stack": ["LangChain", "FAISS", "Streamlit"],
        "source_ref": "builtin_seed",
    },
    {
        "doc_id": "kb_seed_tpl_multi_agent_coder",
        "asset_type": KnowledgeAssetType.TEMPLATE_AND_OSS_FINGERPRINT.value,
        "job_slug": "ai-agent-engineer",
        "title": "热门开源骨架：多 Agent 协作代码生成（Planner/Coder/Reviewer）",
        "content_text": "常见开源库 MetaGPT / ChatDev / OpenHands 衍生套壳：Planner 拆任务、Coder 写代码、Reviewer 审代码，往往仅修改中文 Prompt、更换 Logo 或 Streamlit/Gradio 外壳，缺少核心调度状态机净改动。",
        "tags": ["开源套壳", "多Agent"],
        "tech_stack": ["MetaGPT", "ChatDev", "AutoGen"],
        "source_ref": "https://github.com/FoundationAgents/MetaGPT",
    },
    {
        "doc_id": "kb_seed_gold_001",
        "asset_type": KnowledgeAssetType.GOLD_BENCHMARK_RESUME.value,
        "job_slug": "ai-agent-engineer",
        "title": "优质标杆样本：自研工具调用重试幂等代理网关（含真实踩坑与定量评测）",
        "content_text": "自研轻量工具执行器与预算护栏：基于 SQLite 记录幂等键与状态机，区分临时 503 有界重试与参数错误快速失败；搭建 40 条真实故障回放集将工具重复写入率从 12% 降至 0%；个人开源项目结构简洁但含完整单元测试与故障恢复文档。",
        "tags": ["优质标杆", "原创自研", "故障回放"],
        "tech_stack": ["Python", "SQLite", "FastAPI", "pytest"],
        "source_ref": "builtin_gold_benchmark",
    },
    {
        "doc_id": "kb_seed_intel_toy_value",
        "asset_type": KnowledgeAssetType.FREEFORM_INTEL.value,
        "job_slug": "ai-agent-engineer",
        "title": "团队招聘情报：简易个人 Toy 项目的真实价值高于换皮大仓",
        "content_text": "复盘发现很多优秀候选人的 GitHub 个人项目很小（如几百行 CLI 记账或课程工具），但 commit 连续自然、能讲清取舍与边界；反倒是 star 很高或目录庞大的 Fork 大仓常无本人实质性净改动，必须配合上游 git diff 核验。",
        "tags": ["招聘经验", "原创提权"],
        "tech_stack": ["Git", "AgentOPS"],
        "source_ref": "team_intel",
    },
    {
        "doc_id": "kb_seed_intel_bg_alignment",
        "asset_type": KnowledgeAssetType.FREEFORM_INTEL.value,
        "job_slug": "ai-agent-engineer",
        "title": "团队招聘情报：项目声明必须与资历阶段、业务土壤及 Git 日历三维闭合",
        "content_text": "短期非核心实习却宣称独立主导全公司核心生产重构、几十人内部小场景硬套分布式集群高并发 QPS、或简历写历时半年自研但 Git 仅在投递前突击单次提交全部代码，均为高危包装信号，应生成定向追问锚点移交 M6/M7 实测核验。",
        "tags": ["背景对应", "Git演进", "防包装"],
        "tech_stack": ["Git", "Architecture"],
        "source_ref": "team_intel",
    },
]

BUILTIN_OSS_FINGERPRINTS: list[dict[str, object]] = [
    {
        "fp_id": "fp_metagpt",
        "upstream_repo_url": "https://github.com/FoundationAgents/MetaGPT",
        "repo_name": "MetaGPT",
        "signature_tokens": ["metagpt", "planner", "coder", "reviewer", "softwarecompany", "sop", "rolezero"],
        "key_paths": ["metagpt/roles/", "metagpt/actions/", "metagpt/team.py", "metagpt/environment.py"],
    },
    {
        "fp_id": "fp_dify",
        "upstream_repo_url": "https://github.com/langgenius/dify",
        "repo_name": "Dify",
        "signature_tokens": ["dify", "workflow_engine", "knowledge_pipeline", "app_runner", "dataset_service"],
        "key_paths": ["api/core/workflow/", "api/controllers/console/", "web/app/components/workflow/"],
    },
    {
        "fp_id": "fp_langchain_chatchat",
        "upstream_repo_url": "https://github.com/chatchat-space/Langchain-Chatchat",
        "repo_name": "Langchain-Chatchat",
        "signature_tokens": ["chatchat", "faiss", "kb_chat", "streamlit", "webui_pages"],
        "key_paths": ["server/chat/", "webui_pages/dialogue/", "libs/chatchat-server/"],
    },
    {
        "fp_id": "fp_chatdev",
        "upstream_repo_url": "https://github.com/OpenBMB/ChatDev",
        "repo_name": "ChatDev",
        "signature_tokens": ["chatdev", "chat_chain", "camel", "role_playing", "phase_prompt", "warehouses"],
        "key_paths": ["chatdev/chat_chain.py", "chatdev/phase.py", "camel/agents/"],
    },
    {
        "fp_id": "fp_autogen",
        "upstream_repo_url": "https://github.com/microsoft/autogen",
        "repo_name": "AutoGen",
        "signature_tokens": ["autogen", "conversableagent", "userproxyagent", "groupchatmanager", "assistantagent"],
        "key_paths": ["autogen/agentchat/", "python/packages/autogen-agentchat/"],
    },
    {
        "fp_id": "fp_openhands",
        "upstream_repo_url": "https://github.com/All-Hands-AI/OpenHands",
        "repo_name": "OpenHands",
        "signature_tokens": ["openhands", "opendevin", "agenthub", "codeact_agent", "eventstream"],
        "key_paths": ["openhands/agenthub/", "openhands/runtime/", "openhands/controller/"],
    },
    {
        "fp_id": "fp_crewai",
        "upstream_repo_url": "https://github.com/crewAIInc/crewAI",
        "repo_name": "CrewAI",
        "signature_tokens": ["crewai", "crewbase", "hierarchical", "agents_config", "tasks_config"],
        "key_paths": ["src/crewai/crew.py", "src/crewai/agent.py", "config/agents.yaml"],
    },
    {
        "fp_id": "fp_fastgpt",
        "upstream_repo_url": "https://github.com/labring/FastGPT",
        "repo_name": "FastGPT",
        "signature_tokens": ["fastgpt", "flownode", "datasetdata", "chatitem", "appdetail"],
        "key_paths": ["projects/app/src/", "packages/service/core/workflow/"],
    },
]
