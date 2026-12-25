# M6 实现与任务下发单：18 分钟轻量实战笔试

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M6`（`m6_adversarial_exam`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `security`, `llm_gateway`, `envelopes`）+ 通过 `M0` 消费 **`M5` `InvitationTokenEnvelope(EXAM, SENT)`**、**`M1` `BlueprintSnapshot` & `HardGateEvaluatorPort`**、**`M3` `ForensicLedgerEnvelope`**，完赛发布 **`exam.graded`**（严禁直接 `import m1..m5, m7..m10`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m6_adversarial_exam/**`（`__init__.py`, `cartridges.py`, `sandbox.py`, `design_grader.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m6_adversarial_exam/**`（`ExamPage.tsx`, `M6StudioPanel.tsx`, `api.ts`）
  - `tests/modules/test_m6_adversarial_exam.py`
  - 模块注册入口新增 `M6` 挂载与 `/exam/:token` 路由映射。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m5, m7..m10` 目录。
- **设计禁令（v2.0）**：严禁再实现 `90s` 交卷弹窗 Diff 追问或强硬暗桩羞辱流程。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M6-DES` / `M6-FN` / `exam-paper-ai-agent-v1.md`）

- **专属私有表**：`m6_exam_sessions (exam_session_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, job_slug TEXT NOT NULL, exam_status TEXT NOT NULL, internal_json TEXT NOT NULL, envelope_json TEXT, updated_at TEXT NOT NULL)`。
- **四项实现契约（`ExamService(kernel, depot, handoff_bus, gateway, clock_fn)`）**：
  - **`M6-IMPL-01`（`M5` 令牌握手、18 分钟服务端计时与轻量参数化装卷，`cartridges.py`, `service.py`）**：`start_session(token)` 必调 `depot.require_active_invitation(token, "EXAM")`（未批复抛 `409`）；内置 `ai-agent-lightweight-v1` 试卷（详见 [exam-paper-ai-agent-v1.md](./exam-paper-ai-agent-v1.md)），基于 `sha256(candidate_id)` 参数化 `max_retries` / `timeout_ms` / `idempotency_prefix`；服务端 `clock_fn` 锁定 `18 * 60` 秒（支撑 `M6-DEMO-01`）。
  - **`M6-IMPL-02`（单文件代码修复与净空安全沙箱透明单测，`sandbox.py`）**：`IsolatedPythonSandbox` 以 `python -I -B` + 白名单净空环境变量运行 2 条公开自测 + 4 条隐藏单测（总计 60 分），超时强杀进程树（支撑 `M6-DEMO-02`）。
  - **`M6-IMPL-03`（第 2 题结合简历轻量短设计与 `design_notes[]` 提取，`design_grader.py`）**：生成带候选人项目摘要的 3 个短问，调 `gateway` 按 40 分透明量表评分，提取 `design_notes[]` 写入信封交接给 `M7`；网关异常诚实停驻不乱给 0 分。
  - **`M6-IMPL-04`（温和基础防作弊遥测、直接完卷与 `exam.graded` 回流，`service.py`, `ExamPage.tsx`）**：仅静默记录 `basic_telemetry{blur_count, max_paste_chars, smoke_runs, note_only=True}`，**不弹窗、不自动淘汰**；`/submit` 直接完成判卷写入 `ExamAssessmentEnvelope` 并发射 `exam.graded` 回流 `M5`；逾期扫描调用 `depot.evaluate_hard_gates` 标记 `GATE_EXAM_EXPIRED`（支撑 `M6-DEMO-03`）。

### REST 路由契约（前缀 `/api/m6`）
- `GET /api/m6/cartridges`
- `POST /api/m6/sessions/{token}/start`、`/run-smoke`、`/submit`、`GET /result`
- `POST /api/m6/sweep-expired`
- `GET /api/m6/demos`、`POST /api/m6/demos/{scenario_id}`（运行 `M6-DEMO-01`、`M6-DEMO-02`、`M6-DEMO-03`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m6_adversarial_exam.py`）

| 用例编号 | 对齐需求 | 核心断言（含 18 分钟轻量版与零 90s 追问验证） |
|---|---|---|
| `M6-TC-01` | `M6-DES-01`, `M6-FN-01` | `PENDING_APPROVAL` 令牌开考返回 `409`；`SENT` 态成功装卷，`duration_minutes == 18`，甲乙参数化常量不同且响应零隐藏用例源码；`M6-DEMO-01` 全绿 |
| `M6-TC-02` | `M6-DES-02`, `M6-FN-02` | 部分修复代码准确给出对应部分分（`< 60`）；三处缺陷全修代码获 `60/60`；沙箱内读宿主机假 `AIHR_LLM_API_KEY` 为空且死循环超时干净强杀；`M6-DEMO-02` 全绿 |
| `M6-TC-03` | `M6-DES-03`, `M6-FN-03` | 第 2 题正确引入 `M3` 简历焦点摘要，评分量表总分 `<= 40`，`design_notes[]` 封入 `ExamAssessmentEnvelope` |
| `M6-TC-04` | `M6-DES-04`, `M6-FN-04` | `/submit` 直接返回 `exam_status="GRADED"`（**不存在 `AWAITING_DEFENSE` 或 90s 盲测状态**）；`basic_telemetry.note_only is True` 不改变得分；`passed=True` 发出 `exam.graded` 回流事件；`M6-DEMO-03` 与前端构建全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m6_adversarial_exam.py -v --tb=short
```
