<!-- anchorline-source-sha256: 5a28f107f77b5e0a80f091e6cdab0b01cfc52069809b4b02540abbc05350c438 -->
<!-- anchorline-doc-sha256: 0a4a6ba26aaf805bf708d039cf6fd39289a189cfae45af1d9848520e879b4cd6 -->
# 03 · 代码维度规范与模块解耦边界 (`CD-*`)

> **所属项目**：AIHR 模块化智能招聘攻防系统 ｜ **基线状态**：已锁定 (v1.0) ｜ **Revision**：`r14` ｜ **同源渲染**：由 `.anchorline/baseline.json` 自动生成，严禁手改本文档


本文档对应架构流程图 [`../diagrams/project-flowchart.svg`](../diagrams/project-flowchart.svg) 底层 **L3 代码架构泳道**。静态依赖审计器会自动扫描源码 `import`，凡命中 `forbidden_dependencies` 跨层逆向引用的改动直接判为路径违规。

## `CD-000` M0 微内核信封总线与 Studio 演示底座模块（分层：`kernel_and_studio` · 进行中）

- **白话一句话职责 (`plain_summary`)**：M0 微内核、八大信封契约与 /studio 模块演示沙盘底座代码。
- **通俗详解 (`plain_detail`)**：承载根宪章、总契约与多人协作基线挂载引导脚本、8 大跨模块冻结 Envelope Schema、SQLite WAL 分模块前缀迁移底座、HMAC 跨用途令牌与 LLM 错误分类原语、模块插件注册表，以及前端 /studio 九模块拓扑导航栏与统一三栏步进回放器外壳。
- **设计初衷 (`design_rationale`)**：用极薄微内核冻结 8 大信封 DTO 并提供统一的 /studio 沙盘宿主与模块表前缀守卫，让后续 8 个业务模块像卡带一样独立插拔与演示。
- **归属路径 (`owned_paths`)**：`AGENTS.md`, `README.md`, `.gitignore`, `.mcp.json`, `scripts/setup_anchorline.py`, `docs/0*.md`, `docs/modules/M0-kernel-studio/**`, `pyproject.toml`, `run_server.py`, `backend/aihr/__init__.py`, `backend/aihr/config.py`, `backend/aihr/app.py`, `backend/aihr/kernel/**`, `backend/aihr/modules/__init__.py`, `backend/aihr/modules/m0_studio/**`, `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.mjs`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/kernel/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/app.py:create_app`, `frontend/src/App.tsx`
- **承接功能节点 (`function_ids`)**：`FN-000`
- **允许依赖模块**：`fastapi`, `pydantic`, `sqlite3`, `httpx`
- **严禁依赖模块 (`forbidden_dependencies`)**：`backend/aihr/modules/m1_*..m8_* 内部私有模型`, `_legacy_v0/**`
- **配套测试路径 (`test_paths`)**：`tests/conftest.py`, `tests/modules/test_m0_kernel_studio.py`

## `CD-001` M1 岗位蓝图注册表与确定性硬淘汰规则模块（分层：`domain_module` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M1 岗位蓝图注册表与确定性硬门禁引擎代码。
- **通俗详解 (`plain_detail`)**：实现 m1_blueprints 独立表存储、内置 ai-agent-engineer 蓝图快照与动态新岗位热替换、HardGateRegistry 确定性硬门禁规则引擎及 /studio/m1 沙盘面板。
- **设计初衷 (`design_rationale`)**：将岗位画像、五维行为锚点、技术年代字典与确定性硬门禁抽成可热插拔注册表，换岗位只需新增 BlueprintSnapshot 而不必改动下游核心状态机。
- **归属路径 (`owned_paths`)**：`docs/modules/M1-blueprint-gates/**`, `backend/aihr/modules/m1_blueprint_gates/**`, `frontend/src/modules/m1_blueprint_gates/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m1_blueprint_gates/router.py`, `frontend/src/modules/m1_blueprint_gates/M1StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-001`
- **允许依赖模块**：`backend/aihr/kernel/**`
- **严禁依赖模块 (`forbidden_dependencies`)**：`backend/aihr/modules/m2_*..m8_*`, `_legacy_v0/**`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m1_blueprint_gates.py`

## `CD-002` M2 双通道采集、防注入解析与双态脱敏模块（分层：`domain_module` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M2 双通道采集、防注入解析与双态脱敏代码。
- **通俗详解 (`plain_detail`)**：实现候选人公开投递页 (/apply/:jobSlug)、HR 单文件/ZIP 批量导入、ImapReadonlyAdapterProtocol 预留协议、乱码熵检测进 QUARANTINE_RETRY、1pt 白字越狱扫描、双态脱敏与回邮逐字核验。
- **设计初衷 (`design_rationale`)**：把公开投递/ZIP 解包、乱码隔离、底层白字越狱扫描和实名/盲评双态脱敏收口在 M2，产出干净的 ParsedResumeEnvelope。
- **归属路径 (`owned_paths`)**：`docs/modules/M2-ingestion-redaction/**`, `backend/aihr/modules/m2_ingestion_redaction/**`, `frontend/src/modules/m2_ingestion_redaction/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m2_ingestion_redaction/router.py`, `frontend/src/modules/m2_ingestion_redaction/ApplyPage.tsx`, `frontend/src/modules/m2_ingestion_redaction/M2StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-002`
- **允许依赖模块**：`backend/aihr/kernel/**`, `fitz`, `pdfplumber`, `docx`
- **严禁依赖模块 (`forbidden_dependencies`)**：`backend/aihr/modules/m1_*`, `backend/aihr/modules/m3_*..m8_*`, `_legacy_v0/**`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m2_ingestion_redaction.py`

## `CD-003` M3 五重静态真实性取证引擎模块（分层：`domain_module` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M3 五重静态真实性取证引擎与对照沙盘代码。
- **通俗详解 (`plain_detail`)**：实现指标含水量分类、五锚点工程伤疤雷达、履历重叠与技术年代穿越探针、64-perm MinHash LSH 反套皮聚类、本地/公开 Git 仓库提交熵与 Python AST 假 Agent 深潜探针，产出 ForensicLedgerEnvelope。
- **设计初衷 (`design_rationale`)**：在进入评分器前通过五探针静态取证把悬浮百分比、缺工程伤疤黑话、技术年代穿越、换壳教程项目和单次 commit 空壳假 Agent 全部揪成结构化疑点账本。
- **归属路径 (`owned_paths`)**：`docs/modules/M3-static-forensics/**`, `backend/aihr/modules/m3_static_forensics/**`, `frontend/src/modules/m3_static_forensics/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m3_static_forensics/router.py`, `frontend/src/modules/m3_static_forensics/M3StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-003`
- **允许依赖模块**：`backend/aihr/kernel/**`, `ast`, `subprocess`
- **严禁依赖模块 (`forbidden_dependencies`)**：`backend/aihr/modules/m1_*`, `backend/aihr/modules/m2_*`, `backend/aihr/modules/m4_*..m8_*`, `_legacy_v0/**`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m3_static_forensics.py`

## `CD-004` M4 正交双轴评分与防误杀分流决策模块（分层：`domain_module` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M4 正交双轴评分与防误杀分流决策器代码。
- **通俗详解 (`plain_detail`)**：实现带原文引证强校验（缺真引证自动降回 1 级）的维度评分器、Capability × Authenticity 双轴算分与加减分流水账、五态防误杀分流决策器及 /studio/m4 四象限沙盘，产出 ScoringRouteEnvelope。
- **设计初衷 (`design_rationale`)**：将岗位能力分与真实性置信度正交解耦并强制校验原文引号，配合五态防误杀路由（含灰区暂停与网关故障隔离重试），彻底告别拍脑袋黑盒分。
- **归属路径 (`owned_paths`)**：`docs/modules/M4-scoring-router/**`, `backend/aihr/modules/m4_scoring_router/**`, `frontend/src/modules/m4_scoring_router/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m4_scoring_router/router.py`, `frontend/src/modules/m4_scoring_router/M4StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-004`
- **允许依赖模块**：`backend/aihr/kernel/**`
- **严禁依赖模块 (`forbidden_dependencies`)**：`backend/aihr/modules/m1_*..m3_*`, `backend/aihr/modules/m5_*..m8_*`, `_legacy_v0/**`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m4_scoring_router.py`

## `CD-005` M5 灰区人工复核与发函安全闸门模块（分层：`domain_module` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M5 灰区人工复核、发函安全审批箱与签名令牌代码。
- **通俗详解 (`plain_detail`)**：实现 m5_gray_reviews 灰区拍板队列、m5_outbox 半自动/全自动发函审批箱、email_verified 硬阻断、SENT 态专属 HMAC 令牌激活守卫，以及 LocalOutboxTransport / SmtpOutboundTransport，产出 InvitationTokenEnvelope。
- **设计初衷 (`design_rationale`)**：集中收口灰区人工拍板与外发邮件安全闸门：未核验邮箱硬阻断、APPROVAL_GATE 未批准前令牌绝不激活，批准后既可本地一键直达考核台又可挂载真实 SMTP。
- **归属路径 (`owned_paths`)**：`docs/modules/M5-outbox-gate/**`, `backend/aihr/modules/m5_outbox_gate/**`, `frontend/src/modules/m5_outbox_gate/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m5_outbox_gate/router.py`, `frontend/src/modules/m5_outbox_gate/M5StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-005`
- **允许依赖模块**：`backend/aihr/kernel/**`, `smtplib`
- **严禁依赖模块 (`forbidden_dependencies`)**：`backend/aihr/modules/m1_*..m4_*`, `backend/aihr/modules/m6_*..m8_*`, `_legacy_v0/**`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m5_outbox_gate.py`

## `CD-006` M6 反 AI 三段式灰盒笔试与隔离沙箱模块（分层：`domain_module` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M6 35 分钟三段式反 AI 灰盒笔试与净空评测沙箱代码。
- **通俗详解 (`plain_detail`)**：实现同构变异 ExamCartridge、白名单环境变量限时临时子进程 IsolatedPythonSandbox、模块 A 四级诱饵判卷、模块 B 供词锁定微重构、模块 C 原生 <dialog> 90 秒本人 Diff 行级追问，产出 ExamAssessmentEnvelope。
- **设计初衷 (`design_rationale`)**：一人一卷同构变异 + 表面报错诱饵灰盒排障 + 本人项目生产容错供词锁定 + 交卷瞬间服务端时钟 90 秒 Diff 行级追问，在净空子进程沙箱内精准筛出真动手能力。
- **归属路径 (`owned_paths`)**：`docs/modules/M6-adversarial-exam/**`, `backend/aihr/modules/m6_adversarial_exam/**`, `frontend/src/modules/m6_adversarial_exam/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m6_adversarial_exam/router.py`, `frontend/src/modules/m6_adversarial_exam/ExamPage.tsx`, `frontend/src/modules/m6_adversarial_exam/M6StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-006`
- **允许依赖模块**：`backend/aihr/kernel/**`, `subprocess`
- **严禁依赖模块 (`forbidden_dependencies`)**：`backend/aihr/modules/m1_*..m5_*`, `backend/aihr/modules/m7_*..m8_*`, `_legacy_v0/**`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m6_adversarial_exam.py`

## `CD-007` M7 三权分立红蓝对抗面试引擎模块（分层：`domain_module` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M7 三权分立红蓝对抗面试引擎与左右分屏雷达沙盘代码。
- **通俗详解 (`plain_detail`)**：实现 TacticalPlanner（L1..L5 五级剥洋葱 + 合理谬误诱饵 + 笔试 locked_commitments 对质 + 25s 快问打断）、AST 零数据库写引用的 InterviewerActor、只降不升 IndependentEvaluator、免摄像头混合面试间及左右分屏上帝雷达沙盘，产出 InterviewAssessmentEnvelope。
- **设计初衷 (`design_rationale`)**：AST 级强隔离三权分立（确定性五级漏斗规划器 + 零写权限发问官 + 只降不升独立核证官），叠加合理谬误诱饵、跨材料笔试供词对质与 25 秒反提词器快问打断。
- **归属路径 (`owned_paths`)**：`docs/modules/M7-redblue-interview/**`, `backend/aihr/modules/m7_redblue_interview/**`, `frontend/src/modules/m7_redblue_interview/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m7_redblue_interview/router.py`, `frontend/src/modules/m7_redblue_interview/InterviewPage.tsx`, `frontend/src/modules/m7_redblue_interview/M7StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-007`
- **允许依赖模块**：`backend/aihr/kernel/**`
- **严禁依赖模块 (`forbidden_dependencies`)**：`backend/aihr/modules/m1_*..m6_*`, `backend/aihr/modules/m8_*`, `_legacy_v0/**`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m7_redblue_interview.py`

## `CD-008` M8 法庭级三维验真终审卷宗与全局漏斗看板模块（分层：`domain_module` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M8 法庭级三维验真终审卷宗与全局转化漏斗看板代码。
- **通俗详解 (`plain_detail`)**：实现 DossierSynthesizer（五档定性、水分挤压值 water_squeezed_delta、AI 协同画像、三维主张对质矩阵、Top-3 决定性攻防切片、终面弹药）、全局全链路转化漏斗聚合器及原生 <dialog> 终审卷宗驾驶舱，产出 ExecutiveDossierEnvelope。
- **设计初衷 (`design_rationale`)**：纯只读汇聚全链路信封，计算挤水分前后能力差值，把简历主张、代码/笔试实测与面试供词并排组装为法庭级三维验真终审卷宗与全局转化漏斗。
- **归属路径 (`owned_paths`)**：`docs/modules/M8-executive-dossier/**`, `backend/aihr/modules/m8_executive_dossier/**`, `frontend/src/modules/m8_executive_dossier/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m8_executive_dossier/router.py`, `frontend/src/modules/m8_executive_dossier/M8StudioPanel.tsx`, `frontend/src/modules/m8_executive_dossier/ExecutiveDossierDialog.tsx`
- **承接功能节点 (`function_ids`)**：`FN-008`
- **允许依赖模块**：`backend/aihr/kernel/**`
- **严禁依赖模块 (`forbidden_dependencies`)**：`backend/aihr/modules/m1_*..m7_*`, `_legacy_v0/**`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m8_executive_dossier.py`

