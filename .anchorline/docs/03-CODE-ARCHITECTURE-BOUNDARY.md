<!-- anchorline-source-sha256: 9ba089caac8521a41db29e270174f6b6520cf61452d3cbd865da7edabada66d8 -->
<!-- anchorline-doc-sha256: e53e9c29ad01a4825c06f788b1dfcf914077e44d9a1f03a4cba8858a917daaea -->
# 03 · 代码维度规范与模块解耦边界 (`CD-*`)

> **所属项目**：AIHR 模块化智能招聘攻防系统 ｜ **基线状态**：已锁定 (v2.10) ｜ **Revision**：`r55` ｜ **同源渲染**：由 `.anchorline/baseline.json` 自动生成，严禁手改本文档


本文档对应架构流程图 [`../diagrams/project-flowchart.svg`](../diagrams/project-flowchart.svg) 底层 **L3 代码架构泳道**。静态依赖审计器会自动扫描源码 `import`，凡命中 `forbidden_dependencies` 跨层逆向引用的改动直接判为路径违规。

## `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio)（分层：`infra` · 已验真）

- **白话一句话职责 (`plain_summary`)**：M0 系统底座：统一保管 10 类交接档案、9 类事件总线与 3 个只读端口，提供总控台。
- **通俗详解 (`plain_detail`)**：管理 m0_envelopes、m0_handoff_events 与三大只读内核端口（HardGateEvaluatorPort、KnowledgeBasePort、EvolutionRulePort），提供 /studio 十一模块交接图与四格分步演示框。
- **设计初衷 (`design_rationale`)**：集中承载 10 类冻结信封、EnvelopeDepot、HandoffBus 与 3 大只读端口及 /studio 总控外壳。
- **归属路径 (`owned_paths`)**：`AGENTS.md`, `README.md`, `.gitignore`, `.mcp.json`, `scripts/setup_anchorline.py`, `docs/0*.md`, `docs/modules/M0-kernel-studio/**`, `pyproject.toml`, `run_server.py`, `backend/aihr/__init__.py`, `backend/aihr/config.py`, `backend/aihr/app.py`, `backend/aihr/kernel/**`, `backend/aihr/modules/__init__.py`, `backend/aihr/modules/m0_studio/**`, `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.mjs`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/kernel/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/app.py:create_app`, `backend/aihr/kernel/depot.py:EnvelopeDepot`, `backend/aihr/kernel/handoff.py:HandoffBus`, `frontend/src/App.tsx`
- **承接功能节点 (`function_ids`)**：`FN-000`, `FN-001`, `FN-002`, `FN-003`, `FN-004`, `FN-005`, `FN-006`, `FN-007`, `FN-008`, `FN-009`, `FN-010`
- **允许依赖模块**：仅标准库/基础层
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`, `CD-009`, `CD-010`
- **配套测试路径 (`test_paths`)**：`tests/conftest.py`, `tests/modules/test_m0_kernel_studio.py`

## `CD-001` M1 岗位要求与淘汰红线配置 (m1_blueprint_gates)（分层：`domain` · 已验真）

- **白话一句话职责 (`plain_summary`)**：M1 岗位与红线：配置六维标准、题包、切屏阈值与硬淘汰规则，向全流程发布。
- **通俗详解 (`plain_detail`)**：配置六维权重（单项<=25%）、18 分钟笔试题包 ai-agent-lightweight-v1、七层面试切屏策略与确定性硬淘汰规则并注册 HardGateEvaluatorPort。
- **设计初衷 (`design_rationale`)**：全流程评判标尺与硬红线唯一真源，支持热替换岗位。
- **归属路径 (`owned_paths`)**：`docs/modules/M1-blueprint-gates/**`, `backend/aihr/modules/m1_blueprint_gates/**`, `frontend/src/modules/m1_blueprint_gates/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m1_blueprint_gates/router.py`, `frontend/src/modules/m1_blueprint_gates/M1StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-001`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`, `CD-009`, `CD-010`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m1_blueprint_gates.py`

## `CD-002` M2 简历收集与隐私脱敏 (m2_ingestion_redaction)（分层：`domain` · 已验真）

- **白话一句话职责 (`plain_summary`)**：M2 收简历与脱敏：接纳投递与批量导入，拦坏件与白字作弊，拆隐私后交接 M3 与 M9。
- **通俗详解 (`plain_detail`)**：公开投递与中文 ZIP 批量导入，隔离乱码坏件、抓捕 1pt 白字越狱，拆出实名保管库与盲评正文并发射 resume.parsed 并行通知 M3 与 M9。
- **设计初衷 (`design_rationale`)**：入口防线：核对岗位、拦坏件与白字作弊、拆分隐私并并行交接 M3 与 M9。
- **归属路径 (`owned_paths`)**：`docs/modules/M2-ingestion-redaction/**`, `backend/aihr/modules/m2_ingestion_redaction/**`, `frontend/src/modules/m2_ingestion_redaction/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m2_ingestion_redaction/router.py`, `frontend/src/modules/m2_ingestion_redaction/ApplyPage.tsx`
- **承接功能节点 (`function_ids`)**：`FN-002`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`, `CD-009`, `CD-010`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m2_ingestion_redaction.py`

## `CD-009` M9 招聘全景知识库 (m9_knowledge_hub)（分层：`domain` · 已验真）

- **白话一句话职责 (`plain_summary`)**：M9 招聘全景知识库：存简历/项目/优质标杆/开源指纹/自由情报，向 M3/M7/M10 供料。
- **通俗详解 (`plain_detail`)**：管理 6 类脱敏知识资产，提供向量/BM25+去标题骨架+元数据三层混合召回并向 M0 注册 KnowledgeBasePort；严禁机械定罪抄袭，仅返回 Top-K 供 M3 LLM 研判与 M10 影子回测。
- **设计初衷 (`design_rationale`)**：独立招聘全景知识库：运行时通过事件接收 M8 标杆收藏，静态构建依赖仅需 M0+M2（保持严格无环 DAG）。
- **归属路径 (`owned_paths`)**：`docs/modules/M9-knowledge-hub/**`, `backend/aihr/modules/m9_knowledge_hub/**`, `frontend/src/modules/m9_knowledge_hub/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m9_knowledge_hub/router.py`, `backend/aihr/modules/m9_knowledge_hub/retriever.py`, `frontend/src/modules/m9_knowledge_hub/M9StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-009`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`, `CD-010`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m9_knowledge_hub.py`

## `CD-003` M3 简历深度查假与实测核验 (m3_static_forensics)（分层：`domain` · 已验真）

- **白话一句话职责 (`plain_summary`)**：M3 深度查假与实测：全量 LLM 审查、开源 Diff、AgentOPS 与 Docker 盲盒真实用户测试。
- **通俗详解 (`plain_detail`)**：绑定 PRM-003 与 PRM-004：严禁正则替代研判；必查五项+自由洞察+消费 M10 经验+上报新线索；联动 M9 雷同与优质标杆；个人 Toy 提权 vs 开源库上游真实 git diff 降权；轻量化 AgentOPS T0..T4 体检；加固 Docker 实跑 + 禁读文档黑盒用户测试。
- **设计初衷 (`design_rationale`)**：全系统核心中的核心：100% 全量 LLM 深度审查 + 原创提权/开源 Diff + 轻量化 AgentOPS + Docker 盲盒真实用户测试（运行时通过 M0 EvolutionRulePort 可选消费 M10 规则）。
- **归属路径 (`owned_paths`)**：`docs/modules/M3-static-forensics/**`, `backend/aihr/modules/m3_static_forensics/**`, `frontend/src/modules/m3_static_forensics/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m3_static_forensics/router.py`, `backend/aihr/modules/m3_static_forensics/llm_reviewer.py`, `backend/aihr/modules/m3_static_forensics/blind_ux_agent.py`, `frontend/src/modules/m3_static_forensics/M3StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-003`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`, `CD-009`, `CD-010`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m3_static_forensics.py`

## `CD-004` M4 六维均衡打分与初筛分流 (m4_scoring_router)（分层：`domain` · 已验真）

- **白话一句话职责 (`plain_summary`)**：M4 六维均衡打分：防单项权重过高失衡、无仓平滑重归一，并五向分流交接。
- **通俗详解 (`plain_detail`)**：原文引证强校验降档 + 六维融合（单维权重<=25%、单信号封顶递减、无仓平滑重归一化）+ 六维雷达/切轴气泡/权重校验条 + 五态路由交接 M5/M8/M10。
- **设计初衷 (`design_rationale`)**：用六维融合模型与三道防偏科硬护栏公平承接 M3 的丰富核验维度。
- **归属路径 (`owned_paths`)**：`docs/modules/M4-scoring-router/**`, `backend/aihr/modules/m4_scoring_router/**`, `frontend/src/modules/m4_scoring_router/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m4_scoring_router/router.py`, `frontend/src/modules/m4_scoring_router/M4StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-004`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-005`, `CD-006`, `CD-007`, `CD-008`, `CD-009`, `CD-010`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m4_scoring_router.py`

## `CD-005` M5 人工复核与考试发信 (m5_outbox_gate)（分层：`domain` · 已验真）

- **白话一句话职责 (`plain_summary`)**：M5 复核与发通知：人工拍板灰区简历，审核发送笔试/面试邮件并激活考试链接。
- **通俗详解 (`plain_detail`)**：展示 M4 六维均衡摘要与覆盖度辅助灰区拍板，核验 M2 真回邮，经 APPROVAL_GATE/FULL_AUTO 批准发出并激活 SENT 态考试令牌解锁 M6/M7。
- **设计初衷 (`design_rationale`)**：承接初筛与笔试回流的双向人工把关与发信闸门。
- **归属路径 (`owned_paths`)**：`docs/modules/M5-outbox-gate/**`, `backend/aihr/modules/m5_outbox_gate/**`, `frontend/src/modules/m5_outbox_gate/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m5_outbox_gate/router.py`, `frontend/src/modules/m5_outbox_gate/M5StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-005`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-006`, `CD-007`, `CD-008`, `CD-009`, `CD-010`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m5_outbox_gate.py`

## `CD-006` M6 45 分钟开放工具迷你 Agent 项目实战笔试 (m6_adversarial_exam)（分层：`domain` · 已验真）

- **白话一句话职责 (`plain_summary`)**：M6 45 分钟迷你 Agent 项目实战（5 场景 UTF-8 黑盒 45 分 + 架构审阅 25 分）+ 场景问答（30 分），支持脚手架下载与 .zip 上传。
- **通俗详解 (`plain_detail`)**：内置 ai-agent-project-challenge-v2（售后分诊退单核验迷你 Agent），支持 starter-kit.zip 下载与安全 .zip 上传，python -I -B -X utf8 净空沙箱 5 场景黑盒实测（45分）+ LLM 项目结构与 AgentOPS 审阅（25分）+ 3 题场景问答（30分）。
- **设计初衷 (`design_rationale`)**：贴合开放 AI 工具真实开发方式，根治 Windows 子进程乱码并增强高管越权诱导/503 降级区分度。
- **归属路径 (`owned_paths`)**：`docs/modules/M6-adversarial-exam/**`, `backend/aihr/modules/m6_adversarial_exam/**`, `frontend/src/modules/m6_adversarial_exam/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m6_adversarial_exam/router.py`, `frontend/src/modules/m6_adversarial_exam/ExamPage.tsx`
- **承接功能节点 (`function_ids`)**：`FN-006`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-007`, `CD-008`, `CD-009`, `CD-010`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m6_adversarial_exam.py`

## `CD-007` M7 免摄像头五维全息自由追问面试 (m7_redblue_interview)（分层：`domain` · 已验真）

- **白话一句话职责 (`plain_summary`)**：M7 五维人物侧写自由追问面试：不锁流程、零伪代码、随境适度八股、开发/AI习惯与性格侧写 + 三位一体防作弊护栏。
- **通俗详解 (`plain_detail`)**：AST 级三权隔离执行五维全息自由追问（ai-agent-holistic-freeflow-v2），装填 M3/M9 疑点、开源 git diff、Docker 盲测 Bug 与 M6 笔试笔记四源底案；配备禁复制+Canvas 水印、输入法与分屏检测、全屏防切屏遮罩强管控与可选 KioskClientProtocol。
- **设计初衷 (`design_rationale`)**：不锁提问流程的自由侦探式面试：全面刻画整个人（设计底蕴+随境适度八股+真实诚实+开发/AI习惯+性格归因）。
- **归属路径 (`owned_paths`)**：`docs/modules/M7-redblue-interview/**`, `backend/aihr/modules/m7_redblue_interview/**`, `frontend/src/modules/m7_redblue_interview/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m7_redblue_interview/router.py`, `frontend/src/modules/m7_redblue_interview/InterviewPage.tsx`, `frontend/src/modules/m7_redblue_interview/AntiCheatGuard.ts`
- **承接功能节点 (`function_ids`)**：`FN-007`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-008`, `CD-009`, `CD-010`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m7_redblue_interview.py`

## `CD-008` M8 终审报告与招聘漏斗 (m8_executive_dossier)（分层：`domain` · 已验真）

- **白话一句话职责 (`plain_summary`)**：M8 终审报告与漏斗：汇总三关与盲盒产品实测证据，出录用建议并联动 M9/M10。
- **通俗详解 (`plain_detail`)**：汇聚六维初筛分、原创与开源 Diff 结论、Docker 盲测体验分、18 分钟笔试结果、七层面试与防作弊切屏分级，生成终审对比卷宗与全局漏斗。
- **设计初衷 (`design_rationale`)**：纯只读汇总全流程记录输出终审报告与漏斗，并发射 dossier.synthesized 供 M9 与 M10 消费。
- **归属路径 (`owned_paths`)**：`docs/modules/M8-executive-dossier/**`, `backend/aihr/modules/m8_executive_dossier/**`, `frontend/src/modules/m8_executive_dossier/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m8_executive_dossier/router.py`, `frontend/src/modules/m8_executive_dossier/M8StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-008`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-009`, `CD-010`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m8_executive_dossier.py`

## `CD-010` M10 筛查经验观察与自进化引擎 (m10_evolution_observer)（分层：`domain` · 已验真）

- **白话一句话职责 (`plain_summary`)**：M10 经验自进化：观察新规律与偏差、标杆库影子回测、人工审批热注入 M3 与回滚。
- **通俗详解 (`plain_detail`)**：订阅全链路事件收集 M3 自由洞察、跨关背离与 HR 纠偏，LLM 批量归纳提案并在 M9 优质标杆库跑影子回测，经人工批准后注册 EvolutionRulePort 热注入 M3 并支持一键回滚。
- **设计初衷 (`design_rationale`)**：独立观察与自进化中枢：让筛查系统在受控审批下越筛越准，防粗糙规则误伤真大牛。
- **归属路径 (`owned_paths`)**：`docs/modules/M10-evolution-observer/**`, `backend/aihr/modules/m10_evolution_observer/**`, `frontend/src/modules/m10_evolution_observer/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m10_evolution_observer/router.py`, `backend/aihr/modules/m10_evolution_observer/shadow_backtest.py`, `frontend/src/modules/m10_evolution_observer/M10StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-010`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`, `CD-009`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m10_evolution_observer.py`

