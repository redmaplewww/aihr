# M4 实现与任务下发单：原文引证正交双轴评分与五态分流交接器

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M4`（`m4_scoring_router`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `llm_gateway`, `envelopes`）+ 通过 `M0 EnvelopeDepot` 强依赖消费 **`M1` `BlueprintSnapshot` & `HardGateEvaluatorPort`**、**`M2` `ParsedResumeEnvelope`**、**`M3` `ForensicLedgerEnvelope`**，并订阅 `M3` 发布的 **`forensics.completed`** 事件（严禁直接 `import m1..m3`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m4_scoring_router/**`（`__init__.py`, `rubric_analyzer.py`, `dual_axis_math.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m4_scoring_router/**`（`M4StudioPanel.tsx`, `QuadrantPlot.tsx`, `ScoreLedgerCard.tsx`, `api.ts`）
  - `tests/modules/test_m4_scoring_router.py`
  - 模块注册入口新增 `M4` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m3, m5..m8` 目录。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M4-DES` / `M4-FN`）

- **专属私有表**：`m4_scoring_routes (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, route_decision TEXT NOT NULL, capability_score REAL, authenticity_confidence REAL, risk_tier TEXT, envelope_json TEXT NOT NULL, updated_at TEXT NOT NULL)`。
- **交接服务与事件订阅契约（`ScoringRouterService(kernel, depot, handoff_bus, gateway)`）**：
  - 在 `mount(...)` 时调用 **`handoff_bus.subscribe("forensics.completed", "M4", service.on_forensics_completed)`**，实现 `M3 -> M4` 自动接单！
  - `evaluate_candidate(candidate_id: str, *, cascade: bool = True) -> ScoringRouteEnvelope`：
    1. 从 `depot` 读取 `parsed_env = depot.require_parsed_resume(candidate_id, require_ok=False)`、`blueprint = depot.require_blueprint(parsed_env.job_slug, version=parsed_env.blueprint_version)`、`forensic_env = depot.get_forensic_ledger(candidate_id)` 及 `hard_gate_hits = depot.evaluate_hard_gates(blueprint, ...)`；
    2. 依次执行以下三项核心计算，落盘 `m4_scoring_routes` 并写入 **`depot.publish_envelope(...)` + `handoff_bus.emit("scoring.routed", "M4", candidate_id, payload_summary=route.route_decision, cascade=cascade)`**：
       - **`M4-IMPL-01`（原文引证强校验评估器，`rubric_analyzer.py`）**：核验 `evidence_quote` 是否真实命中 `parsed_env.blind_eval_view.redacted_text`，无真引证的 `raw_level >= 2` 强制压回 `effective_level=1, downgraded=True`（支撑 `M4-DEMO-01`）。
       - **`M4-IMPL-02`（正交双轴算分与闭合置信度账单，`dual_axis_math.py`）**：独立合成 `capability_score (0..100)` 与带 `ConfidenceAdjustment[]` 流水明细的 `authenticity_confidence (0..100)`（支撑 `M4-DEMO-02`）。
       - **`M4-IMPL-03`（五态防误杀路由与网关容错停驻，`service.py`）**：区分 `HARD_REJECTED`、`EXAM_ELIGIBLE`、`PAUSED_GRAY_REVIEW`、`ARCHIVED_LOW_FIT` 与 `QUARANTINE_RETRY`（捕获 `LLMTransientError` 或上游 `parse_status != "OK"` 必落入此态，支撑 `M4-DEMO-03`）。

### REST 路由契约（前缀 `/api/m4`）
- `POST /api/m4/evaluate/{candidate_id}`、`GET /api/m4/routes`、`GET /api/m4/routes/{candidate_id}`
- `GET /api/m4/demos`、`POST /api/m4/demos/{scenario_id}`（执行 `M4-DEMO-01`、`M4-DEMO-02`、`M4-DEMO-03`，返回四段式 `DemoRunResult`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m4_scoring_router.py`）

| 用例编号 | 对齐需求 | 核心断言（含 `M1/M2/M3 -> M4 -> M5` 交接验证） |
|---|---|---|
| `M4-TC-01` | `M4-DES-01`, `M4-FN-01` | `raw_level=3` 但 `evidence_quote` 不在 `M2` 盲评原文中时，断言 `effective_level == 1` 且 `downgraded is True` |
| `M4-TC-02` | `M4-DES-02`, `M4-FN-02` | 双轴算分与 `ConfidenceAdjustment` 明细加总严格闭合；**模拟 `HandoffBus.emit("forensics.completed")` 验证 `M4` 自动接单产出 `ScoringRouteEnvelope` 写入 `EnvelopeDepot` 并发出 `scoring.routed` 事件** |
| `M4-TC-03` | `M4-DES-03`, `M4-FN-03` | 注入抛 `LLMTransientError(503)` 网关时产出 `QUARANTINE_RETRY` 绝不落入 `ARCHIVED_LOW_FIT`；`M2` 传入 `tampering_signals` 经 `depot.evaluate_hard_gates` 准确路由 `HARD_REJECTED`；`M4-DEMO-01..03` 与前端构建全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m4_scoring_router.py -v --tb=short
```
