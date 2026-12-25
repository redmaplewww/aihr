# AIHR 功能文档 ↔ 代码双向追溯索引（TRACEABILITY-INDEX）

本索引用于保证后续修改任何功能时，都能**秒级定位对应的功能文档、后端代码、前端组件、测试用例与回退标签**。

## 1. 追溯规范

1. **源码锚点规范**：
   - Python 文件头部与核心类/函数/路由处标注：`# TRACE: M{i}-FN-0k / M{i}-DES-0k / M{i}-IMPL-0k -> docs/modules/M{i}-<slug>/functional.md`
   - TypeScript/React 文件头部与核心组件处标注：`// TRACE: M{i}-FN-0k / M{i}-DEMO-0k -> docs/modules/M{i}-<slug>/functional.md`
   - 自动化测试校验该模块全部 `M{i}-FN-*` 与 `M{i}-DEMO-*` 在真实源码中均存在 `TRACE:` 锚点。
2. **随时一键回退标签（Git Tags）**：
   - `baseline-v2.0-docs`：纯文档与 `v2.0` 基线起点（零业务代码，随时可回到干净基线）。
   - `module-m0-verified`：`M0` 底座与流程总控台通过全部单测、构建、浏览器实测与 8 关门禁后的稳定锚点。
   - 常用回退命令：`git status` → `git switch -c rollback-work <tag>`（安全新建分支回看/修改，不丢失现有历史）。

---

## 2. 十一模块总览与实现进度

| 模块 | 中文名称 | 功能文档入口 | 代码状态 | 验收回退标签 |
|---|---|---|---|---|
| `M0` | 系统底座与流程总控台 | [functional.md](./modules/M0-kernel-studio/functional.md) | 已实现并验收 | `module-m0-verified` |
| `M1` | 岗位要求与淘汰红线 | [functional.md](./modules/M1-blueprint-gates/functional.md) | 待开发 | — |
| `M2` | 简历收集与隐私脱敏 | [functional.md](./modules/M2-ingestion-redaction/functional.md) | 待开发 | — |
| `M9` | 招聘全景知识库 | [functional.md](./modules/M9-knowledge-hub/functional.md) | 待开发 | — |
| `M3` | 简历深度查假与实测核验 | [functional.md](./modules/M3-static-forensics/functional.md) | 待开发 | — |
| `M4` | 六维均衡打分与初筛分流 | [functional.md](./modules/M4-scoring-router/functional.md) | 待开发 | — |
| `M5` | 人工复核与考试发信 | [functional.md](./modules/M5-outbox-gate/functional.md) | 待开发 | — |
| `M6` | 18 分钟轻量实战笔试 | [functional.md](./modules/M6-adversarial-exam/functional.md) | 待开发 | — |
| `M7` | 免摄像头七层 AI 追问面试 | [functional.md](./modules/M7-redblue-interview/functional.md) | 待开发 | — |
| `M8` | 终审报告与招聘漏斗 | [functional.md](./modules/M8-executive-dossier/functional.md) | 待开发 | — |
| `M10` | 筛查经验观察与自进化引擎 | [functional.md](./modules/M10-evolution-observer/functional.md) | 待开发 | — |

---

## 3. `M0` 系统底座与流程总控台（功能编号 ↔ 代码位置明细）

| 功能 / 演示编号 | 对应文档章节 | 后端文件与关键符号 | 前端文件与组件 | 自动化测试 |
|---|---|---|---|---|
| `M0-FN-01` / `M0-DEMO-01` | [M0 functional.md](./modules/M0-kernel-studio/functional.md) | [envelopes.py](../backend/aihr/kernel/envelopes.py) (`CANONICAL_ENVELOPE_CLASSES`, 10 类 frozen 信封, `DemoRunResult`) · [demo_cases.py](../backend/aihr/modules/m0_studio/demo_cases.py) (`_run_demo_01`) | [StepPlayer.tsx](../frontend/src/kernel/StepPlayer.tsx) · [types.ts](../frontend/src/kernel/types.ts) | `test_m0_tc_01_ten_frozen_envelopes_and_demo_01` |
| `M0-FN-02` | [M0 functional.md](./modules/M0-kernel-studio/functional.md) | [db_core.py](../backend/aihr/kernel/db_core.py) (`SQLiteKernel`, `apply_module_migrations`, `health_info`) · [router.py](../backend/aihr/modules/m0_studio/router.py) (`GET /api/m0/health`) | [App.tsx](../frontend/src/App.tsx)（「系统运行状态」弹窗） | `test_m0_tc_02_sqlite_wal_and_table_prefix_guard` |
| `M0-FN-03` / `M0-DEMO-02` | [M0 functional.md](./modules/M0-kernel-studio/functional.md) | [security.py](../backend/aihr/kernel/security.py) (`sign_purpose_token`, `verify_purpose_token`, `detect_prompt_injection_text`) · [llm_gateway.py](../backend/aihr/kernel/llm_gateway.py) (`OpenAICompatibleGateway`, `classify_httpx_error`) · [demo_cases.py](../backend/aihr/modules/m0_studio/demo_cases.py) (`_run_demo_02`) | [StepPlayer.tsx](../frontend/src/kernel/StepPlayer.tsx) | `test_m0_tc_03_hmac_purpose_isolation_and_error_classification` |
| `M0-FN-04` / `M0-DEMO-03` | [M0 functional.md](./modules/M0-kernel-studio/functional.md) | [depot.py](../backend/aihr/kernel/depot.py) (`EnvelopeDepot`, `HandoffPreconditionError`, 3 大只读端口) · [handoff.py](../backend/aihr/kernel/handoff.py) (`HandoffBus`, `emit`, `subscribe`) · [app.py](../backend/aihr/app.py) (`HTTP 409/403` 全局处理器) · [demo_cases.py](../backend/aihr/modules/m0_studio/demo_cases.py) (`_run_demo_03`) | [App.tsx](../frontend/src/App.tsx)（「候选人流转追踪」弹窗） · [StepPlayer.tsx](../frontend/src/kernel/StepPlayer.tsx) | `test_m0_tc_04_depot_precondition_409_ports_and_handoff_cascade` |
| `M0-FN-05` / `M0-DEMO-04` | [M0 functional.md](./modules/M0-kernel-studio/functional.md) | [registry.py](../backend/aihr/kernel/registry.py) (`ModuleRegistry`, `build_default_descriptors`, `build_default_edges`) · [router.py](../backend/aihr/modules/m0_studio/router.py) (`GET /api/m0/topology`, `/demos`, `POST /demo/{id}`) · [demo_cases.py](../backend/aihr/modules/m0_studio/demo_cases.py) (`_run_demo_04`) · [run_server.py](../run_server.py) | [TopologyBar.tsx](../frontend/src/kernel/TopologyBar.tsx) · [NativeDialog.tsx](../frontend/src/kernel/NativeDialog.tsx) · [styles.css](../frontend/src/kernel/styles.css) | `test_m0_tc_05_parking_topology_ui_hygiene_and_health` · `test_m0_traceability_anchors_present` |
