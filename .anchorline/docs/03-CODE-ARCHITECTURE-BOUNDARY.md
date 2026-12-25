<!-- anchorline-source-sha256: 816300f9d741e238836f4f65549618bbe85b52b7810c90598911a12f3fd93111 -->
<!-- anchorline-doc-sha256: c5e685cbafaba524420c47dadd0cad9e564a02a76f1948b7c5810d7673d51b19 -->
# 03 · 代码维度规范与模块解耦边界 (`CD-*`)

> **所属项目**：AIHR 模块化智能招聘攻防系统 ｜ **基线状态**：已锁定 (v1.0) ｜ **Revision**：`r5` ｜ **同源渲染**：由 `.anchorline/baseline.json` 自动生成，严禁手改本文档


本文档对应架构流程图 [`../diagrams/project-flowchart.svg`](../diagrams/project-flowchart.svg) 底层 **L3 代码架构泳道**。静态依赖审计器会自动扫描源码 `import`，凡命中 `forbidden_dependencies` 跨层逆向引用的改动直接判为路径违规。

## `CD-000` M0 微内核信封交接仓、阶段事件总线与 Studio 演示底座模块（分层：`infra` · 进行中）

- **白话一句话职责 (`plain_summary`)**：M0 微内核：八大信封契约、信封交接仓、事件级联总线与 /studio 宿主。
- **通俗详解 (`plain_detail`)**：承载八大冻结信封 (envelopes.py)、跨模块信封交接仓 (depot.py, 表 m0_envelopes)、双模阶段交接总线 (handoff.py, 表 m0_handoff_events)、SQLite WAL 分表迁移守卫、HMAC/LLM 公共原语，以及前端 /studio 九模块交接拓扑画布与四段式交接步进播放器。
- **设计初衷 (`design_rationale`)**：作为全系统唯一的契约与交接中枢，集中承载八大冻结信封、EnvelopeDepot 交接仓、HandoffBus 双模级联事件总线与 /studio 拓扑回放器外壳，供 M1..M8 单向依赖接入。
- **归属路径 (`owned_paths`)**：`AGENTS.md`, `README.md`, `.gitignore`, `.mcp.json`, `scripts/setup_anchorline.py`, `docs/0*.md`, `docs/modules/M0-kernel-studio/**`, `pyproject.toml`, `run_server.py`, `backend/aihr/__init__.py`, `backend/aihr/config.py`, `backend/aihr/app.py`, `backend/aihr/kernel/**`, `backend/aihr/modules/__init__.py`, `backend/aihr/modules/m0_studio/**`, `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.mjs`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/kernel/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/app.py:create_app`, `backend/aihr/kernel/depot.py:EnvelopeDepot`, `backend/aihr/kernel/handoff.py:HandoffBus`, `frontend/src/App.tsx`
- **承接功能节点 (`function_ids`)**：`FN-000`, `FN-001`, `FN-002`, `FN-003`, `FN-004`, `FN-005`, `FN-006`, `FN-007`, `FN-008`
- **允许依赖模块**：仅标准库/基础层
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/conftest.py`, `tests/modules/test_m0_kernel_studio.py`

## `CD-001` M1 岗位蓝图标尺发布与确定性硬门禁端口模块（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M1 岗位蓝图标尺发布与确定性硬门禁端口模块（向 M2..M8 交接标尺）。
- **通俗详解 (`plain_detail`)**：管理 m1_blueprints 版本化岗位蓝图（内置 ai-agent-engineer 并支持热替换新岗位）与确定性硬门禁注册表，每次保存同步向 M0 EnvelopeDepot 发布 BlueprintSnapshot 与 blueprint.published 事件，向全链路下游交接评测标尺。
- **设计初衷 (`design_rationale`)**：维护岗位画像标尺与确定性硬门禁规则，将版本化 BlueprintSnapshot 发布进 M0 EnvelopeDepot 并向内核注册 HardGateEvaluatorPort 供下游 M2/M3/M4/M5/M6/M7 消费。
- **归属路径 (`owned_paths`)**：`docs/modules/M1-blueprint-gates/**`, `backend/aihr/modules/m1_blueprint_gates/**`, `frontend/src/modules/m1_blueprint_gates/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m1_blueprint_gates/router.py`, `frontend/src/modules/m1_blueprint_gates/M1StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-001`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m1_blueprint_gates.py`

## `CD-002` M2 多通道防注入采集、双态脱敏与简历信封交接模块（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M2 多通道防注入采集脱敏模块（消费 M1 蓝图，向 M3/M4/M5/M8 交接简历信封）。
- **通俗详解 (`plain_detail`)**：依赖 M0 读取 M1 激活岗位快照，执行公开投递/ZIP 解包、乱码隔离(QUARANTINE_RETRY)、1pt 白字越狱扫描与双态脱敏，向 M0 EnvelopeDepot 发布 ParsedResumeEnvelope（BlindEvalView 交接 M3/M4，IdentityVault 受控交接 M5/M8）并发出 resume.parsed 交接事件。
- **设计初衷 (`design_rationale`)**：前置通过 M0 校验 M1 岗位蓝图存在性，完成防注入解析与实名/盲评双态脱敏后，将 ParsedResumeEnvelope 写入交接仓并发布 resume.parsed 自动触发 M3 取证。
- **归属路径 (`owned_paths`)**：`docs/modules/M2-ingestion-redaction/**`, `backend/aihr/modules/m2_ingestion_redaction/**`, `frontend/src/modules/m2_ingestion_redaction/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m2_ingestion_redaction/router.py`, `frontend/src/modules/m2_ingestion_redaction/ApplyPage.tsx`, `frontend/src/modules/m2_ingestion_redaction/M2StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-002`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m2_ingestion_redaction.py`

## `CD-003` M3 五探针静态真实性取证与疑点靶单交接模块（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M3 五探针静态取证模块（接单 M1+M2，向 M4/M6/M7/M8 交接取证账本与疑点种子）。
- **通俗详解 (`plain_detail`)**：通过 M0 消费 M1 BlueprintSnapshot 与 M2 OK 态 BlindEvalView（非 OK 态抛 409 拒绝握手），运行指标含水量、五锚点伤疤、年代穿越、64-perm LSH 反套皮与 Git/AST 空壳探针，向 M0 发布 ForensicLedgerEnvelope 与 forensics.completed 事件交接 M4/M6/M7/M8。
- **设计初衷 (`design_rationale`)**：订阅 M2 的 resume.parsed 事件并结合 M1 年代字典/套皮库执行五探针客观取证，将 ForensicLedgerEnvelope 与 HYP-* 疑点种子交接给 M4 算分、M6 出重构题、M7 面试追问与 M8 终审对质。
- **归属路径 (`owned_paths`)**：`docs/modules/M3-static-forensics/**`, `backend/aihr/modules/m3_static_forensics/**`, `frontend/src/modules/m3_static_forensics/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m3_static_forensics/router.py`, `frontend/src/modules/m3_static_forensics/M3StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-003`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m3_static_forensics.py`

## `CD-004` M4 原文引证正交双轴算分与五态分流交接模块（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M4 双轴算分与五态分流模块（接单 M1+M2+M3，向 M5 发函门与 M8 交接路由）。
- **通俗详解 (`plain_detail`)**：通过 M0 读取 M1 蓝图快照与硬门禁求值端口、M2 盲评原文及 M3 取证台账，执行无真引证强制降档与双轴正交算分，向 M0 发布五态 ScoringRouteEnvelope 与 scoring.routed 事件（准入与灰区自动交接 M5，网关 503 停驻 QUARANTINE_RETRY）。
- **设计初衷 (`design_rationale`)**：订阅 M3 forensics.completed 事件，汇合 M1 Rubric/硬门禁端口与 M2 盲评原文做强引证双轴算分，产出五态 ScoringRouteEnvelope 并发布 scoring.routed 交接给 M5 发函/灰区队列与 M8 初筛基线。
- **归属路径 (`owned_paths`)**：`docs/modules/M4-scoring-router/**`, `backend/aihr/modules/m4_scoring_router/**`, `frontend/src/modules/m4_scoring_router/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m4_scoring_router/router.py`, `frontend/src/modules/m4_scoring_router/M4StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-004`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-005`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m4_scoring_router.py`

## `CD-005` M5 灰区人工拍板、发函安全闸门与准入令牌握手模块（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M5 灰区拍板与外发令牌枢纽（承接 M4/M6 事件，向 M6/M7 交接 SENT 准入令牌）。
- **通俗详解 (`plain_detail`)**：通过 M0 订阅 M4 初筛分流与 M6 笔试过线事件，读取 M1 outbound_mode 与 M2 IdentityVault 回邮核验状态（未核验置 BLOCKED_INVALID_EMAIL），经灰区拍板与 APPROVAL_GATE 批准后将 SENT 态 InvitationTokenEnvelope 写入交接仓并发出 invitation.updated 解锁 M6/M7。
- **设计初衷 (`design_rationale`)**：双向交接枢纽：既订阅 M4 scoring.routed 承接灰区人工拍板与笔试发函，又订阅 M6 exam.graded(passed=True) 回流签发面试函，并向 M6/M7 提供 SENT 态 InvitationTokenEnvelope 开考/开面准入握手。
- **归属路径 (`owned_paths`)**：`docs/modules/M5-outbox-gate/**`, `backend/aihr/modules/m5_outbox_gate/**`, `frontend/src/modules/m5_outbox_gate/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m5_outbox_gate/router.py`, `frontend/src/modules/m5_outbox_gate/M5StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-005`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m5_outbox_gate.py`

## `CD-006` M6 反 AI 三段式灰盒笔试、隔离沙箱与供词锁交接模块（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M6 三段式反 AI 笔试模块（握手 M5+M1+M3，完赛回流 M5 发函并向 M7 交接供词锁）。
- **通俗详解 (`plain_detail`)**：通过 M0 强制握手 M5 SENT 态 EXAM 令牌（未批复抛 409），结合 M1 题包与 M3 核心疑点运行同构变异诱饵灰盒净空沙箱、抽取模块 B LockedCommitment 供词参数与 90s 本人 Diff 追问，向 M0 发布 ExamAssessmentEnvelope 与 exam.graded 回流 M5 发面试函并移交 M7/M8。
- **设计初衷 (`design_rationale`)**：开考前必须经 M0 校验 M5 SENT 态 EXAM 令牌，读取 M1 题包配置与 M3 简历疑点出题；交卷完赛后发布 ExamAssessmentEnvelope 与 exam.graded 事件，一键触发 M5 面试待发函回流并将 LockedCommitment 供词锁交接给 M7 对质。
- **归属路径 (`owned_paths`)**：`docs/modules/M6-adversarial-exam/**`, `backend/aihr/modules/m6_adversarial_exam/**`, `frontend/src/modules/m6_adversarial_exam/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m6_adversarial_exam/router.py`, `frontend/src/modules/m6_adversarial_exam/ExamPage.tsx`, `frontend/src/modules/m6_adversarial_exam/M6StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-006`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m6_adversarial_exam.py`

## `CD-007` M7 三权分立红蓝对抗面试与跨阶段供词对质模块（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M7 三权分立对抗面试模块（汇合 M5+M1+M3+M6 供词锁，完赛向 M8 交接面试信封）。
- **通俗详解 (`plain_detail`)**：通过 M0 握手 M5 SENT 态 INTERVIEW 令牌，汇聚 M1 剧本、M3 静态疑点种子与 M6 笔试锁定供词，以 AST 级三权分立驱动五级剥洋葱、合理谬误诱饵、L5 跨材料当面对质与 25s 反提词器打断，完赛向 M0 发布 InterviewAssessmentEnvelope 与 interview.completed 交接 M8。
- **设计初衷 (`design_rationale`)**：开面前握手 M5 SENT 态 INTERVIEW 令牌，同时消费 M3 静态疑点(HYP-*/FAKE_AGENT_STUB)与 M6 笔试 LockedCommitment 锁定供词执行跨阶段当面对质，完赛发布 interview.completed 自动触发 M8 合成终审卷宗。
- **归属路径 (`owned_paths`)**：`docs/modules/M7-redblue-interview/**`, `backend/aihr/modules/m7_redblue_interview/**`, `frontend/src/modules/m7_redblue_interview/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m7_redblue_interview/router.py`, `frontend/src/modules/m7_redblue_interview/InterviewPage.tsx`, `frontend/src/modules/m7_redblue_interview/M7StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-007`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m7_redblue_interview.py`

## `CD-008` M8 全链路信封汇聚、法庭级三维验真终审卷宗与全局漏斗模块（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M8 法庭级终审卷宗收口模块（只读汇聚 M1..M7 全套交接信封合成三维卷宗与漏斗）。
- **通俗详解 (`plain_detail`)**：订阅 exam.graded / interview.completed 事件并通过 M0 EnvelopeDepot 只读汇聚 M1..M7 全部交接信封，计算水分挤压值 (claimed - verified)，合成简历×笔试×面试三维主张对质矩阵、Top-3 决定性切片、终面弹药及全局闭合转化漏斗。
- **设计初衷 (`design_rationale`)**：作为全链路交接收口端，订阅 M6/M7 完赛事件并从 M0 EnvelopeDepot 只读汇聚 M1..M7 全部阶段信封，输出三维供词对质卷宗与全局闭合转化漏斗。
- **归属路径 (`owned_paths`)**：`docs/modules/M8-executive-dossier/**`, `backend/aihr/modules/m8_executive_dossier/**`, `frontend/src/modules/m8_executive_dossier/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m8_executive_dossier/router.py`, `frontend/src/modules/m8_executive_dossier/M8StudioPanel.tsx`, `frontend/src/modules/m8_executive_dossier/ExecutiveDossierDialog.tsx`
- **承接功能节点 (`function_ids`)**：`FN-008`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m8_executive_dossier.py`

