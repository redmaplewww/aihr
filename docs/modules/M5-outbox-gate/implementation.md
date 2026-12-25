# M5 实现与任务下发单：灰区人工复核与发函安全闸门

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M5`（`m5_outbox_gate`）
- **前置依赖模块**：`M0`（信封与 HMAC 令牌原语）；只读消费 `M1/M2/M4/M6` 信封
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m5_outbox_gate/**`（`__init__.py`, `transports.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m5_outbox_gate/**`（`M5StudioPanel.tsx`, `MailPreviewDialog.tsx`, `api.ts`）
  - `tests/modules/test_m5_outbox_gate.py`
  - 模块注册入口新增 `M5` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m4, m6..m8` 目录。

---

## 1. 接口签名与数据表契约（对齐 `M5-DES` / `M5-FN`）

- **专属表**：
  - `m5_gray_reviews (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, status TEXT NOT NULL, reviewer TEXT, note TEXT, updated_at TEXT NOT NULL)`
  - `m5_outbox (outbox_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, job_slug TEXT NOT NULL, invite_type TEXT NOT NULL, outbox_status TEXT NOT NULL, envelope_json TEXT NOT NULL, created_at TEXT NOT NULL)`
- **核心子组件契约**：
  - **`M5-IMPL-01`（高分存疑灰区人工拍板台，`service.py`）**：`OutboxGateService.decide_gray(candidate_id, decision: Literal["approve_exam", "reject"], reviewer, note) -> InvitationTokenEnvelope | None`，支撑 `M5-DEMO-01`。
  - **`M5-IMPL-02`（`APPROVAL_GATE` / `FULL_AUTO` 双模审批发件箱与可插拔传输层，`service.py`, `transports.py`）**：`ingest_scoring_route(...)`、`enqueue_interview_after_exam(...)`、`approve_and_send(outbox_id, reviewer)`，内置 `LocalOutboxTransport` 与 `SmtpOutboundTransport`，支撑 `M5-DEMO-02`。
  - **`M5-IMPL-03`（回邮核验硬阻断与已发送专属令牌激活守卫，`service.py`）**：当 `email_verified=False` 时强制置为 `BLOCKED_INVALID_EMAIL` 禁止外发；`verify_active_invitation(token, expected_type)` 仅当 `outbox_status == "SENT"` 时放行，未批复 `PENDING_APPROVAL` 抛 `PermissionError` -> HTTP `409`，支撑 `M5-DEMO-03`。
- **REST 路由契约（前缀 `/api/m5`）**：
  - `GET /api/m5/gray-queue`、`POST /api/m5/gray-queue/{candidate_id}/decide`
  - `GET /api/m5/outbox`、`POST /api/m5/outbox/{outbox_id}/approve`
  - `GET /api/m5/demos`、`POST /api/m5/demos/{scenario_id}`（执行 `M5-DEMO-01`、`M5-DEMO-02`、`M5-DEMO-03`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m5_outbox_gate.py`）

| 用例编号 | 对齐需求 | 核心断言 |
|---|---|---|
| `M5-TC-01` | `M5-DES-01`, `M5-FN-01` | `PAUSED_GRAY_REVIEW` 信封进入灰区表且不产生任何发函记录；`approve_exam` 正常生成待发笔试函，`reject` 正常归档 |
| `M5-TC-02` | `M5-DES-02`, `M5-FN-02` | `APPROVAL_GATE` 下未点击 `approve` 前调用 `verify_active_invitation` 必被拒绝（防越门禁抢跑）；`approve` 后落盘本地信件并通过校验；`FULL_AUTO` 直接 `SENT` |
| `M5-TC-03` | `M5-DES-03`, `M5-FN-03` | `email_verified=False` 时强制置为 `BLOCKED_INVALID_EMAIL` 且禁止 `approve`；笔试与面试令牌用途严格隔离；`M5-DEMO-01..03` 与前端构建全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m5_outbox_gate.py -v --tb=short
```
