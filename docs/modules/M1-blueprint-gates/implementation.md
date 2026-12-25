# M1 实现与任务下发单：岗位要求与淘汰红线配置

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M1`（`m1_blueprint_gates`）
- **前置依赖模块**：`M0`（通过 `from aihr.kernel...` 依赖 `SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `envelopes`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m1_blueprint_gates/**`（`__init__.py`, `builtin_ai_agent.py`, `hard_gates.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m1_blueprint_gates/**`（`M1StudioPanel.tsx`, `BlueprintEditorDialog.tsx`, `api.ts`）
  - `tests/modules/test_m1_blueprint_gates.py`
  - 允许在 `backend/aihr/modules/__init__.py` 与 `frontend/src/App.tsx` 的模块注册表中新增 `M1` 挂载条目。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及其他任何 `m2..m8` 目录。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M1-DES` / `M1-FN`）

### M1-IMPL-01：内置岗位蓝图快照与启动自动交接注册（`builtin_ai_agent.py`, `__init__.py`）
- 内置 `ai-agent-engineer` 默认 `BlueprintSnapshot(v1)`（6 个评分维度且单维权重 `<= 25%`、`exam_cartridge_id="ai-agent-lightweight-v1"`、`exam_duration_minutes=18`、`interview_focus_policy`、`tech_release_catalog`、`template_skeletons`）。
- 在模块 `mount(app, kernel, depot, handoff_bus)` 启动钩子中：幂等落盘内置蓝图并立即调用 `depot.publish_blueprint(snapshot)`，确保下游 `M2..M8` 随时可从 `EnvelopeDepot` 读取激活标尺（支撑 `M1-DEMO-01`）。

### M1-IMPL-02：独立表持久化与 `EnvelopeDepot + HandoffBus` 双写同步（`store.py`）
- **专属私有表**：`m1_blueprints (slug TEXT PRIMARY KEY, version INTEGER NOT NULL, payload_json TEXT NOT NULL, updated_at TEXT NOT NULL)`。
- **核心类 `BlueprintStore(kernel: SQLiteKernel, depot: EnvelopeDepot, handoff_bus: HandoffBus)`**：
  - `ensure_builtins() -> BlueprintSnapshot`
  - `list_snapshots() -> list[BlueprintSnapshot]` / `get_snapshot(slug: str) -> BlueprintSnapshot | None`
  - `upsert_blueprint(payload: BlueprintUpsertRequest) -> BlueprintSnapshot`：校验维度非空且权重和合法（否则 HTTP `422`），更新 `m1_blueprints`（已存在则 `version + 1`），**同步调用 `depot.publish_blueprint(snapshot)` 与 `handoff_bus.emit("blueprint.published", "M1", snapshot.slug)`**（支撑 `M1-DEMO-02`）。

### M1-IMPL-03：确定性硬门禁注册表与内核只读端口桥接（`hard_gates.py`）
- 定义 `HardGateRuleProtocol` 与 `HardGateRegistry`（内置 `PromptInjectionGateRule` -> `GATE_PROMPT_INJECTION`、`BlueprintHardReqGateRule` -> `GATE_BLUEPRINT_HARD_REQ`、`ExamExpiredGateRule` -> `GATE_EXAM_EXPIRED`）。
- 在 `mount(...)` 时调用 **`depot.register_hard_gate_evaluator(registry.evaluate_all)`**，使下游 `M4/M6` 可直接经 `depot.evaluate_hard_gates(...)` 消费确定性硬门禁判定（支撑 `M1-DEMO-03`）。

### REST 路由契约（前缀 `/api/m1`）
- `GET /api/m1/blueprints`、`GET /api/m1/blueprints/{slug}`、`PUT /api/m1/blueprints/{slug}`
- `GET /api/m1/hard-gates`、`POST /api/m1/hard-gates/dry-run`
- `GET /api/m1/demos`、`POST /api/m1/demos/{scenario_id}`（执行 `M1-DEMO-01`、`M1-DEMO-02`、`M1-DEMO-03`，返回含 `upstream_inputs` 与 `emitted_events` 的四段式 `DemoRunResult`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m1_blueprint_gates.py`）

| 用例编号 | 对齐需求 | 核心断言（含跨模块交接仓验证） |
|---|---|---|
| `M1-TC-01` | `M1-DES-01`, `M1-FN-01` | 挂载 `M1` 后直接通过 **`M0` `depot.require_blueprint("ai-agent-engineer")`** 即可读到完整 `v1` 快照（5 维锚点、年代字典、套皮库齐备）；`M1-DEMO-01` 步进与交接事件完整 |
| `M1-TC-02` | `M1-DES-02`, `M1-FN-02` | `PUT /api/m1/blueprints/distributed-backend` 新增及二次更新时 `version` 递增，`depot.require_blueprint("distributed-backend")` 实时同步拿到最新版且 `m0_handoff_events` 记录 `blueprint.published`；非法权重返回 `422` 且不污染交接仓 |
| `M1-TC-03` | `M1-DES-03`, `M1-FN-03` | 不直接调用 `M1` 私有类、仅通过 **`M0` `depot.evaluate_hard_gates(...)`** 即可准确触发 3 条确定性硬门禁，且同质化启发式输入返回 `hits=[]` 零误杀；`M1-DEMO-02`、`M1-DEMO-03` 与前端构建/`clean-ui-copy` 全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m1_blueprint_gates.py -v --tb=short
```
