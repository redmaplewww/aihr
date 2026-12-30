# AIHR 功能文档 ↔ 代码双向追溯索引（TRACEABILITY-INDEX）

本索引用于保证后续修改任何功能时，都能**秒级定位对应的功能文档、后端代码、前端组件、测试用例与回退标签**。

## 1. 追溯规范

1. **源码锚点规范**：
   - Python 文件头部与核心类/函数/路由处标注：`# TRACE: M{i}-FN-0k / M{i}-DES-0k / M{i}-IMPL-0k -> docs/modules/M{i}-<slug>/functional.md`
   - TypeScript/React 文件头部与核心组件处标注：`// TRACE: M{i}-FN-0k / M{i}-DEMO-0k -> docs/modules/M{i}-<slug>/functional.md`
2. **随时一键回退标签（Git Tags）**：
   - `baseline-v2.0-docs`：纯文档与 `v2.0` 基线起点（零业务代码，随时可回到干净基线）。
   - `module-m0-verified`：`M0` 底座与流程总控台通过全部单测、构建、浏览器实测与 8 关门禁后的稳定锚点。
   - `all-11-modules-verified`：`M0..M10` 全部十一模块前后端、31/31 测试、构建、浏览器实测与 AnchorLine 门禁通过后的封版锚点。
   - `ui-polish-seed-aispot-verified`：界面瑞士编辑风美化（`clean-ui-copy` + 可滚动单行导航轨 + 响应式表格）、内置 6 名仿真候选人幂等测试数据、`llm_gateway.py` 代理与 JSON 围栏容错修复，以及 `aispot-ds`（`deepseek-v4.1-flash-1214`）真实 API 全链路联调通过后的封版锚点。
   - `enterprise-ui-charts-verified`：企业级左侧深色导航 SaaS 工作台重构、零依赖 SVG 图表套件（`EnterpriseCharts.tsx`）、可折叠开发沙盘抽屉（`ModuleDemoDrawer.tsx`）、`M6` 电子试卷+红笔批改、`M7` 聊天记录+逐轮判官暗评、`M8` 三维抽象元能力雷达（自学能力 / AI 意识 / 工程边界）与全 11 模块图表化升级。
   - `m7-holistic-freeflow-verified`：`M7` 废除僵化 `D1..D7` 与手写伪代码，升级为不锁提问流程的五维全息人物侧写自由追击引擎（`ai-agent-holistic-freeflow-v2`，随境适度八股 `<=2` 次且不连续、开发/AI 习惯与性格归因原话侧写、`InterviewAssessmentEnvelope.person_portrait`），并通过王晨曦 8 轮 / 赵子轩 6 轮 `aispot-ds` 真模型高压拷打实测与否定词归因修复（AnchorLine `LOCKED v2.6`）。
   - `m6-agent-project-exam-verified`：永久根治 Windows `python -I` `GBK (cp936)` 导致 `M6` 沙箱中文乱码（强制 `-X utf8` + `sys.stdout.reconfigure(encoding="utf-8")` + `PYTHONUTF8=1`），并将 `M6` 升级为 **45 分钟开放工具迷你 Agent 项目实战（`ai-agent-project-challenge-v2`：`.zip` 脚手架下载 / 防 zip-slip 安全上传 + 5 大黑盒业务/攻防场景 45 分 + LLM 架构与 AgentOPS 审阅 25 分）+ 结合简历场景问答（30 分）**，经王晨曦（91/100）与赵子轩（37/100）真实 `aispot-ds` 在线阅卷及全库 22 表 `0` 乱码扫描验收（AnchorLine `LOCKED v2.9`）。
   - `candidate-portal-129-deployed`：打通求职者一体化公开门户（`/apply/:slug` 秒级投递 + `PORTAL` 域令牌防枚举续考 + `BackgroundTasks` 异步初筛自动刷新直达 45 分钟笔试 → 过线直连免摄像头面试）、`OpenAICompatibleGateway` 实盘 SSE 流式读取防 Cloudflare 缓冲超时、前端 `/aihr/` 子路径自适应（`basePath.ts`），并部署至 129 服务器 `https://129.211.3.209/aihr/`（`127.0.0.1:18795`，`aihr.service`，Nginx 白名单硬拦 `/aihr/studio` 与管理接口返回 `403`）。
   - 常用回退命令：`git status` → `git switch -c rollback-work <tag>`（安全新建分支回看/修改，不丢失现有历史）。

---

## 2. 十一模块总览与实现进度

| 模块 | 中文名称 | 功能文档入口 | 后端目录 | 前端入口 | 测试文件 | 代码状态 |
|---|---|---|---|---|---|---|
| `M0` | 系统底座与流程总控台 | [functional.md](./modules/M0-kernel-studio/functional.md) | `backend/aihr/kernel/` + `modules/m0_studio/` | `frontend/src/kernel/` + `App.tsx` | `tests/modules/test_m0_kernel_studio.py` | 已实现并验收 |
| `M1` | 岗位要求与淘汰红线 | [functional.md](./modules/M1-blueprint-gates/functional.md) | `backend/aihr/modules/m1_blueprint_gates/` | `M1StudioPanel.tsx` | `tests/modules/test_m1_blueprint_gates.py` | 已实现并验收 |
| `M2` | 简历收集与隐私脱敏 | [functional.md](./modules/M2-ingestion-redaction/functional.md) | `backend/aihr/modules/m2_ingestion_redaction/` | `M2StudioPanel.tsx` + `ApplyPage.tsx` (`/apply/:slug`) | `tests/modules/test_m2_ingestion_redaction.py` | 已实现并验收 |
| `M9` | 招聘全景知识库 | [functional.md](./modules/M9-knowledge-hub/functional.md) | `backend/aihr/modules/m9_knowledge_hub/` | `M9StudioPanel.tsx` | `tests/modules/test_m9_knowledge_hub.py` | 已实现并验收 |
| `M3` | 简历深度查假与实测核验 | [functional.md](./modules/M3-static-forensics/functional.md) | `backend/aihr/modules/m3_static_forensics/` | `M3StudioPanel.tsx` | `tests/modules/test_m3_static_forensics.py` | 已实现并验收 |
| `M4` | 六维均衡打分与初筛分流 | [functional.md](./modules/M4-scoring-router/functional.md) | `backend/aihr/modules/m4_scoring_router/` | `M4StudioPanel.tsx` + `SixDimRadar.tsx` | `tests/modules/test_m4_scoring_router.py` | 已实现并验收 |
| `M5` | 人工复核与考试发信 | [functional.md](./modules/M5-outbox-gate/functional.md) | `backend/aihr/modules/m5_outbox_gate/` | `M5StudioPanel.tsx` | `tests/modules/test_m5_outbox_gate.py` | 已实现并验收 |
| `M6` | 45 分钟迷你 Agent 项目实战笔试 | [functional.md](./modules/M6-adversarial-exam/functional.md) | `backend/aihr/modules/m6_adversarial_exam/` | `M6StudioPanel.tsx` + `ExamPage.tsx` (`/exam/:token`) | `tests/modules/test_m6_adversarial_exam.py` | 已实现并验收 |
| `M7` | 免摄像头五维全息自由追问面试 | [functional.md](./modules/M7-redblue-interview/functional.md) | `backend/aihr/modules/m7_redblue_interview/` | `M7StudioPanel.tsx` + `InterviewPage.tsx` (`/interview/:token`) | `tests/modules/test_m7_redblue_interview.py` | 已实现并验收 |
| `M8` | 终审报告与招聘漏斗 | [functional.md](./modules/M8-executive-dossier/functional.md) | `backend/aihr/modules/m8_executive_dossier/` | `M8StudioPanel.tsx` | `tests/modules/test_m8_executive_dossier.py` | 已实现并验收 |
| `M10` | 筛查经验观察与自进化引擎 | [functional.md](./modules/M10-evolution-observer/functional.md) | `backend/aihr/modules/m10_evolution_observer/` | `M10StudioPanel.tsx` | `tests/modules/test_m10_evolution_observer.py` | 已实现并验收 |

---

## 3. 核心红线与关键符号速查

| 红线 / 能力 | 精确代码位置 | 关键断言测试 |
|---|---|---|
| **M0 三大只读内核端口与 409 门禁** | [depot.py](../backend/aihr/kernel/depot.py) (`EnvelopeDepot`, `HandoffPreconditionError`, `get_candidate_portal_status`) · [handoff.py](../backend/aihr/kernel/handoff.py) (`HandoffBus`) · [security.py](../backend/aihr/kernel/security.py) (`EXAM/INTERVIEW/PORTAL` 隔离签名) · [seed_data.py](../backend/aihr/modules/m0_studio/seed_data.py) (`seed_realistic_demo_dataset`) · [llm_gateway.py](../backend/aihr/kernel/llm_gateway.py) (`OpenAICompatibleGateway`, SSE 流式读取, `trust_env=False`) · [basePath.ts](../frontend/src/kernel/basePath.ts) (`withBase`, `stripBase`, `installBasePathFetchInterceptor`) · [EnterpriseCharts.tsx](../frontend/src/kernel/EnterpriseCharts.tsx) · [ModuleDemoDrawer.tsx](../frontend/src/kernel/ModuleDemoDrawer.tsx) | `test_m0_tc_04_depot_precondition_409_ports_and_handoff_cascade` · `test_m0_seed_sample_data_idempotent_and_json_fence` |
| **M1 单维 ≤25% 与确定性硬淘汰** | [builtin_ai_agent.py](../backend/aihr/modules/m1_blueprint_gates/builtin_ai_agent.py) · [hard_gates.py](../backend/aihr/modules/m1_blueprint_gates/hard_gates.py) · [store.py](../backend/aihr/modules/m1_blueprint_gates/store.py) | `test_m1_tc_02_upsert_version_bump_and_422_guard` · `test_m1_tc_03_hard_gate_port_deterministic_only` |
| **M2 防 zip-slip / 1pt 白字越狱 / 双态脱敏** | [adapters.py](../backend/aihr/modules/m2_ingestion_redaction/adapters.py) · [parser.py](../backend/aihr/modules/m2_ingestion_redaction/parser.py) · [redactor.py](../backend/aihr/modules/m2_ingestion_redaction/redactor.py) | `test_m2_tc_01..04` |
| **M9 零 PII 强拒与三层混合召回（含 8 大开源目录树 `key_paths` 指纹）** | [builtin_seeds.py](../backend/aihr/modules/m9_knowledge_hub/builtin_seeds.py) · [indexer.py](../backend/aihr/modules/m9_knowledge_hub/indexer.py) · [retriever.py](../backend/aihr/modules/m9_knowledge_hub/retriever.py) · [service.py](../backend/aihr/modules/m9_knowledge_hub/service.py) | `test_m9_tc_01..05` |
| **M3 全量 LLM 禁正则 / 安全浅克隆与零 PII `git log` / 非 Fork 强行上游 `git diff` / 背景五维对齐 / 加固 Docker 盲盒** | [repo_collector.py](../backend/aihr/modules/m3_static_forensics/repo_collector.py) (`clone_repo_to_workspace`, `extract_git_log_forensics`) · [kb_context.py](../backend/aihr/modules/m3_static_forensics/kb_context.py) · [llm_reviewer.py](../backend/aihr/modules/m3_static_forensics/llm_reviewer.py) · [prompts.py](../backend/aihr/modules/m3_static_forensics/prompts.py) (`PRM-003` v2) · [oss_diff_audit.py](../backend/aihr/modules/m3_static_forensics/oss_diff_audit.py) · [agentops_probe.py](../backend/aihr/modules/m3_static_forensics/agentops_probe.py) · [docker_sandbox.py](../backend/aihr/modules/m3_static_forensics/docker_sandbox.py) (`build_and_run_repo_probe`) · [blind_ux_agent.py](../backend/aihr/modules/m3_static_forensics/blind_ux_agent.py) | `test_m3_tc_01..07` |
| **M4 原文引证降档、仓库/盲盒客观证据硬锚定与防偏科数学护栏** | [rubric_analyzer.py](../backend/aihr/modules/m4_scoring_router/rubric_analyzer.py) · [balanced_math.py](../backend/aihr/modules/m4_scoring_router/balanced_math.py) · [service.py](../backend/aihr/modules/m4_scoring_router/service.py) | `test_m4_tc_01..05` |
| **M5 灰区人工拍板与双向发信门禁** | [service.py](../backend/aihr/modules/m5_outbox_gate/service.py) · [transports.py](../backend/aihr/modules/m5_outbox_gate/transports.py) | `test_m5_tc_01..03` |
| **M6 45 分钟开放工具迷你 Agent 项目实战（强制 UTF-8 沙箱 / .zip 收发 / 黑盒 45 + 架构 25 + 问答 30）** | [cartridges.py](../backend/aihr/modules/m6_adversarial_exam/cartridges.py) (`build_starter_zip_bytes`, `extract_uploaded_zip_bytes`, `render_reference_project`) · [sandbox.py](../backend/aihr/modules/m6_adversarial_exam/sandbox.py) (`IsolatedPythonSandbox.run_project`, `-X utf8`) · [design_grader.py](../backend/aihr/modules/m6_adversarial_exam/design_grader.py) (`run_static_agentops_hygiene`, `grade_project_and_qa`) · [service.py](../backend/aihr/modules/m6_adversarial_exam/service.py) (`get_starter_zip`, `upload_project_zip`, `list_admin_papers`) · [ExamPage.tsx](../frontend/src/modules/m6_adversarial_exam/ExamPage.tsx) · [M6StudioPanel.tsx](../frontend/src/modules/m6_adversarial_exam/M6StudioPanel.tsx) | `test_m6_tc_01_02_03_04_05_agent_project_exam_and_utf8_sandbox` |
| **M7 五维全息人物侧写自由追问（零伪代码 / 零 25s 快问 / 随境八股 <=2）+ 聊天记录与侧写暗评** | [playbooks.py](../backend/aihr/modules/m7_redblue_interview/playbooks.py) · [planner.py](../backend/aihr/modules/m7_redblue_interview/planner.py) (`plan_next_freeflow_move`) · [actor.py](../backend/aihr/modules/m7_redblue_interview/actor.py) · [evaluator.py](../backend/aihr/modules/m7_redblue_interview/evaluator.py) (`build_person_portrait`) · [service.py](../backend/aihr/modules/m7_redblue_interview/service.py) (`person_portrait`, `list_admin_transcripts`, `get_admin_transcript`) · [AntiCheatGuard.ts](../frontend/src/modules/m7_redblue_interview/AntiCheatGuard.ts) · [WatermarkedQuestionCanvas.tsx](../frontend/src/modules/m7_redblue_interview/WatermarkedQuestionCanvas.tsx) · [M7StudioPanel.tsx](../frontend/src/modules/m7_redblue_interview/M7StudioPanel.tsx) | `test_m7_tc_01_actor_ast_isolation_and_no_rigid_pseudocode` · `test_m7_tc_02_03_04_holistic_freeflow_portrait_and_anti_cheat` |
| **M8 纯只读终审报告、闭合漏斗与三维元能力画像** | [synthesizer.py](../backend/aihr/modules/m8_executive_dossier/synthesizer.py) (`synthesize_dossier`, `compute_meta_competencies`) · [funnel_stats.py](../backend/aihr/modules/m8_executive_dossier/funnel_stats.py) · [M8StudioPanel.tsx](../frontend/src/modules/m8_executive_dossier/M8StudioPanel.tsx) | `test_m8_tc_01_02_03_three_verdicts_halfway_and_closed_funnel` |
| **M10 观察线索 + 标杆库红牌影子回测 + 热注入与回滚** | [observer.py](../backend/aihr/modules/m10_evolution_observer/observer.py) · [shadow_backtest.py](../backend/aihr/modules/m10_evolution_observer/shadow_backtest.py) · [service.py](../backend/aihr/modules/m10_evolution_observer/service.py) | `test_m10_tc_01_02_03_04_observe_synthesize_backtest_approve_rollback` |
