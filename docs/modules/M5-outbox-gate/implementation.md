# M5 实现与任务下发单：灰区人工复核、发函安全闸门与准入令牌双向握手

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M5`（`m5_outbox_gate`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `security`, `envelopes`）+ 通过 `M0 EnvelopeDepot` 强依赖消费 **`M1` `BlueprintSnapshot`**、**`M2` `ParsedResumeEnvelope.identity_vault`**、**`M4` `ScoringRouteEnvelope`**、**`M6` `ExamAssessmentEnvelope`**，并同时订阅 **`scoring.routed`** 与 **`exam.graded`** 两类事件（严禁直接 `import m1..m4, m6..m8`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m5_outbox_gate/**`（`__init__.py`, `transports.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m5_outbox_gate/**`（`M5StudioPanel.tsx`, `MailPreviewDialog.tsx`, `api.ts`）
  - `tests/modules/test_m5_outbox_gate.py`
  - 模块注册入口新增 `M5` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m4, m6..m8` 目录。

---

## 1. 接口签名与双向交接接线契约（对齐 `M5-DES` / `M5-FN`）

- **专属私有表**：
  - `m5_gray_reviews (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, status TEXT NOT NULL, reviewer TEXT, note TEXT, updated_at TEXT NOT NULL)`
  - `m5_outbox (outbox_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, job_slug TEXT NOT NULL, invite_type TEXT NOT NULL, outbox_status TEXT NOT NULL, envelope_json TEXT NOT NULL, created_at TEXT NOT NULL)`
- **双向事件订阅与交接发布契约（`OutboxGateService(kernel, depot, handoff_bus, transport)`）**：
  - 在 `mount(...)` 时同时注册两条跨模块订阅：
    1. **`handoff_bus.subscribe("scoring.routed", "M5", service.on_scoring_routed)`**（自动承接 `M4` 初筛结果）；
    2. **`handoff_bus.subscribe("exam.graded", "M5", service.on_exam_graded)`**（自动承接 `M6` 笔试过线回流签发面试函！）。
  - **三项核心主干方法**：
    - **`M5-IMPL-01`（高分存疑灰区人工拍板，`service.py`）**：`decide_gray(candidate_id, decision: Literal["approve_exam", "reject"], reviewer, note) -> InvitationTokenEnvelope | None`，拍板通过即转入笔试发函入列并同步 `EnvelopeDepot`（支撑 `M5-DEMO-01`）。
    - **`M5-IMPL-02`（双阶段 `APPROVAL_GATE / FULL_AUTO` 发函审批与回流处理，`service.py`, `transports.py`）**：`ingest_scoring_route(candidate_id)`、`enqueue_interview_after_exam(candidate_id)`、`approve_and_send(outbox_id, reviewer) -> InvitationTokenEnvelope`；每次状态变化（`PENDING_APPROVAL -> SENT`）均同步调用 **`depot.publish_envelope("InvitationTokenEnvelope", ...)` + `handoff_bus.emit("invitation.updated", "M5", candidate_id)`**，内置 `LocalOutboxTransport` 与 `SmtpOutboundTransport`（支撑 `M5-DEMO-02`）。
    - **`M5-IMPL-03`（联动 `M2` 回邮硬阻断与下游 `M6/M7` 准入令牌激活同步，`service.py`）**：读取 `depot.require_parsed_resume(candidate_id, require_ok=False).identity_vault`，若 `email_verified == False` 强制置 `outbox_status="BLOCKED_INVALID_EMAIL"` 写入交接仓并拒绝 `approve_and_send`（抛 HTTP `409`）；确保仅 `SENT` 态令牌可通过 `depot.require_active_invitation(token, expected_type)`（支撑 `M5-DEMO-03`）。

### REST 路由契约（前缀 `/api/m5`）
- `GET /api/m5/gray-queue`、`POST /api/m5/gray-queue/{candidate_id}/decide`
- `GET /api/m5/outbox`、`POST /api/m5/outbox/{outbox_id}/approve`
- `GET /api/m5/demos`、`POST /api/m5/demos/{scenario_id}`（执行 `M5-DEMO-01`、`M5-DEMO-02`、`M5-DEMO-03`，返回四段式 `DemoRunResult`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m5_outbox_gate.py`）

| 用例编号 | 对齐需求 | 核心断言（含 `M4 -> M5 <-> M6/M7` 双向交接验证） |
|---|---|---|
| `M5-TC-01` | `M5-DES-01`, `M5-FN-01` | 模拟 `HandoffBus.emit("scoring.routed")` 携带 `PAUSED_GRAY_REVIEW` 信封时，`M5` 自动入列灰区表且不签发激活令牌；人工 `approve_exam` 后生成笔试函并同步写入 `EnvelopeDepot` |
| `M5-TC-02` | `M5-DES-02`, `M5-FN-02` | `APPROVAL_GATE` 下未点击 `approve` 前调用 `depot.require_active_invitation(token, "EXAM")` 必抛 `HandoffPreconditionError (409)`；`approve` 后立即通过校验；**模拟 `HandoffBus.emit("exam.graded")` (`passed=True`) 验证 `M5` 自动接单生成 `INTERVIEW` 面试邀约函** |
| `M5-TC-03` | `M5-DES-03`, `M5-FN-03` | `M2` 信封 `email_verified=False` 时强制置为 `BLOCKED_INVALID_EMAIL` 且禁止 `approve`；`EXAM` 与 `INTERVIEW` 令牌跨用途验签必败；`M5-DEMO-01..03` 与前端构建全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m5_outbox_gate.py -v --tb=short
```
