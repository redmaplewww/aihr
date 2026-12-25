# M0 实现与任务下发单：系统底座与流程总控台

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M0`（`m0_kernel_studio`）
- **前置依赖模块**：无（全系统交接底座，供 `M1..M10` 单向依赖）
- **允许读写路径（Write-Set Whitelist）**：
  - `pyproject.toml`、`run_server.py`
  - `backend/aihr/__init__.py`、`backend/aihr/config.py`、`backend/aihr/app.py`
  - `backend/aihr/kernel/**`（`envelopes.py`, `db_core.py`, `security.py`, `llm_gateway.py`, `depot.py`, `handoff.py`, `registry.py`）
  - `backend/aihr/modules/__init__.py`、`backend/aihr/modules/m0_studio/**`
  - `frontend/package.json`、`frontend/tsconfig.json`、`frontend/vite.config.mjs`、`frontend/index.html`
  - `frontend/src/main.tsx`、`frontend/src/App.tsx`、`frontend/src/kernel/**`
  - `tests/conftest.py`、`tests/modules/test_m0_kernel_studio.py`
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`README.md`、`docs/**`、`_legacy_v0/**`（`_legacy_v0` 仅只读参考，禁直接 `import`）
  - `backend/aihr/modules/m1_*` 至 `m8_*`（未下发模块严禁提前偷写业务代码）

---

## 1. 接口签名与交接底座实现契约（对齐 `M0-DES` / `M0-FN`）

### M0-IMPL-01：十大不可变跨模块交接信封与四格演示返回契约（`backend/aihr/kernel/envelopes.py`）
- 使用 `ConfigDict(frozen=True)` 定义 `00-BASELINE-CHARTER.md` 第二节全部 10 类信封及共享枚举（`RouteDecision`, `RiskTier`, `VerdictTier`, `AiUsageProfile`, `HandoffEventType`, `WorkflowStepTrace`, `HandoffEventRecord`）。
- 定义四格沙盘统一返回结构：`DemoRunResult(module_id: str, scenario_id: str, title: str, upstream_inputs: list[dict[str, Any]], steps: list[WorkflowStepTrace], output_envelope: dict[str, Any] | None, emitted_events: list[HandoffEventRecord])`，支撑 `M0-DEMO-01`。

### M0-IMPL-02：SQLite WAL 内核与分模块前缀迁移器（`backend/aihr/kernel/db_core.py`）
- `SQLiteKernel(db_path: Path)`：`connect()` 强制开启 `WAL`、`foreign_keys=ON`、`busy_timeout=15000`。
- `apply_module_migrations(module_id: str, migrations: list[tuple[int, str]])`：校验业务模块 DDL 创建的表名必须以 `{module_id.lower()}_` 开头（`M0` 自身拥有 `m0_schema_migrations`, `m0_envelopes`, `m0_handoff_events`），违规抛 `ValueError`。

### M0-IMPL-03：无状态安全与 LLM 网关原语（`backend/aihr/kernel/security.py`, `llm_gateway.py`）
- `sign_purpose_token(payload: dict, purpose: Literal["EXAM", "INTERVIEW"], secret: str, ttl_seconds: int) -> str`
- `verify_purpose_token(token: str, expected_purpose: Literal["EXAM", "INTERVIEW"], secret: str, now_ts: int | None = None) -> dict`（篡改或跨用途抛 `TokenSecurityError`）
- `detect_prompt_injection_text(text: str) -> str | None`
- `OpenAICompatibleGateway` & `classify_httpx_error(exc: Exception) -> LLMTransientError | LLMContractError`（严格读 `status_code`，支撑 `M0-DEMO-02`）。

### M0-IMPL-04：跨模块信封交接仓 `EnvelopeDepot` 与阶段事件总线 `HandoffBus`（`depot.py`, `handoff.py`）
- **内核交接表**：
  - `m0_envelopes (envelope_type TEXT NOT NULL, subject_id TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1, status_tag TEXT NOT NULL, payload_json TEXT NOT NULL, produced_by TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY (envelope_type, subject_id, version))`
  - `m0_handoff_events (event_id TEXT PRIMARY KEY, event_type TEXT NOT NULL, producer_module TEXT NOT NULL, subject_id TEXT NOT NULL, target_modules_json TEXT NOT NULL, dispatch_status TEXT NOT NULL, detail TEXT, created_at TEXT NOT NULL)`
- **`EnvelopeDepot` 核心方法**：
  - `publish_blueprint(snapshot: BlueprintSnapshot)` / `require_blueprint(job_slug: str, version: int | None = None) -> BlueprintSnapshot`
  - `register_hard_gate_evaluator(fn: HardGateEvaluatorPort)` / `evaluate_hard_gates(...)`、`register_knowledge_port(fn: KnowledgeBasePort)` / `query_knowledge(...)`、`register_evolution_rule_port(fn: EvolutionRulePort)` / `get_active_evolution_rules(...)`
  - `publish_envelope(envelope_type: str, subject_id: str, status_tag: str, produced_by: str, envelope: BaseModel)`
  - `require_parsed_resume(candidate_id: str, *, require_ok: bool = True) -> ParsedResumeEnvelope`
  - `get_forensic_ledger(candidate_id: str) -> ForensicLedgerEnvelope | None` / `require_forensic_ledger(candidate_id: str) -> ForensicLedgerEnvelope`
  - `get_scoring_route(candidate_id: str) -> ScoringRouteEnvelope | None` / `require_scoring_route(candidate_id: str) -> ScoringRouteEnvelope`
  - `require_active_invitation(signed_token: str, expected_type: Literal["EXAM", "INTERVIEW"]) -> InvitationTokenEnvelope`（验签 + 核对交接仓最新 `outbox_status == "SENT"`）
  - `get_exam_assessment(candidate_id: str) -> ExamAssessmentEnvelope | None` / `get_interview_assessment(candidate_id: str) -> InterviewAssessmentEnvelope | None`
  - 前置缺失或状态不符统一抛 `HandoffPreconditionError(missing_stage, expected_status, detail)`，FastAPI 全局异常处理器映射为 **HTTP `409 Conflict`**。
- **`HandoffBus` 核心方法**：
  - `subscribe(event_type: HandoffEventType, consumer_module: str, handler: Callable[[HandoffEvent], None])`
  - `emit(event_type: HandoffEventType, producer_module: str, subject_id: str, payload_summary: str = "", *, cascade: bool = True) -> HandoffEventRecord`（若目标消费者尚未挂载则记 `dispatch_status="AWAITING_DOWNSTREAM_MODULE"`；支撑 `M0-DEMO-03`）。

### M0-IMPL-05：动态模块注册中心、交接拓扑 API 与前端四格沙盘外壳（`registry.py`, `frontend/src/kernel/`）
- `AIHRModuleDescriptor` 显式声明 `module_id`, `title`, `depends_on_modules`, `upstream_envelopes`, `produced_envelope`, `subscribed_events`, `emitted_events`, `mount(app, kernel, depot, handoff_bus)`。
- REST API（`/api/m0`）：`GET /api/m0/health`、`GET /api/m0/topology`（返回 9 模块节点、有向交接边清单、挂载状态与可用演示剧本）、`GET /api/m0/handoffs/{subject_id}`、`POST /api/m0/demo/{scenario_id}`（分别执行 `M0-DEMO-01`、`M0-DEMO-02`、`M0-DEMO-03`、`M0-DEMO-04`）。
- 前端 `frontend/src/kernel/`：`TopologyBar.tsx`（含可点击交接边说明弹窗）、`StepPlayer.tsx`（四格：左样本、上输入交接卡、中内部步进、右输出信封与交接事件）、`NativeDialog.tsx`、`styles.css`。

---

## 2. 自动化测试矩阵（`tests/modules/test_m0_kernel_studio.py`）

| 用例编号 | 对齐需求 | 核心断言（严禁 mock 核心逻辑或 skip） |
|---|---|---|
| `M0-TC-01` | `M0-DES-01`, `M0-FN-01` | 全部 10 类跨模块交接信封满足 `frozen=True`（原地改属性必抛 `ValidationError`），JSON 往返无损；`M0-DEMO-01` 返回完整信封契约链 |
| `M0-TC-02` | `M0-DES-02`, `M0-FN-02` | `PRAGMA journal_mode` 返回 `wal`；合法前缀 `m1_test` 迁移幂等成功，跨模块越界建表（如 `M2` 尝试建 `m1_hack`）必抛 `ValueError` |
| `M0-TC-03` | `M0-DES-03`, `M0-FN-03` | HMAC 令牌篡改与 `EXAM`/`INTERVIEW` 跨用途混用必抛 `TokenSecurityError`；含 `'503'` 请求号的 HTTP 400 绝不误判为 `LLMTransientError`；`M0-DEMO-02` 全绿 |
| `M0-TC-04` | `M0-DES-04`, `M0-FN-04` | `EnvelopeDepot` 写入/读取信封版本准确；对 `QUARANTINE_RETRY` 简历调 `require_parsed_resume(require_ok=True)` 或对 `PENDING_APPROVAL` 令牌调 `require_active_invitation` 必抛 `HandoffPreconditionError`（API 返回 HTTP `409`）；`HandoffBus` 注册模拟下游消费者可自动级联触发，`M0-DEMO-03` 全绿 |
| `M0-TC-05` | `M0-DES-05`, `M0-FN-05` | 未注册下游消费者时 `HandoffBus.emit` 记录 `AWAITING_DOWNSTREAM_MODULE` 零报错（`M0-DEMO-04`）；`tsc --noEmit` 与 `vite build` 退出码 `0`；`/studio` 与 `/api/m0/topology` 返回完整十一模块有向交接边且全前端零命中 AI 味禁用词 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m compileall -q backend tests run_server.py
python -m pytest tests/modules/test_m0_kernel_studio.py -v --tb=short
```
