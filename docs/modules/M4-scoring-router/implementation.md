# M4 实现与任务下发单：六维均衡打分与初筛分流

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M4`（`m4_scoring_router`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `llm_gateway`, `envelopes`）+ 通过 `M0` 消费 **`M1` `BlueprintSnapshot` & `HardGateEvaluatorPort`**、**`M2` `ParsedResumeEnvelope`**、**`M3` `ForensicLedgerEnvelope`**，订阅 **`forensics.completed`**（严禁直接 `import m1..m3, m5..m10`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m4_scoring_router/**`（`__init__.py`, `rubric_analyzer.py`, `balanced_math.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m4_scoring_router/**`（`M4StudioPanel.tsx`, `SixDimRadar.tsx`, `AxisBubbleChart.tsx`, `WeightCapBar.tsx`, `api.ts`）
  - `tests/modules/test_m4_scoring_router.py`
  - 模块注册入口新增 `M4` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m3, m5..m10` 目录。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M4-DES` / `M4-FN`）

- **专属私有表**：`m4_scoring_routes (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, route_decision TEXT NOT NULL, total_balanced_score REAL, capability_score REAL, authenticity_confidence REAL, coverage_ratio TEXT NOT NULL, envelope_json TEXT NOT NULL, updated_at TEXT NOT NULL)`。
- **事件订阅与主干服务（`ScoringRouterService(kernel, depot, handoff_bus, gateway)`）**：
  - `mount(...)` 时调用 `handoff_bus.subscribe("forensics.completed", "M4", service.on_forensics_completed)`。
- **四项主干实现契约**：
  - **`M4-IMPL-01`（原文引证强校验评估器，`rubric_analyzer.py`）**：逐字校验 `evidence_quote` 是否命中 `M2 blind_eval_view.redacted_text`，无真引证且 `raw_level >= 2` 强制压回 `effective_level=1, downgraded=True`（支撑 `M4-DEMO-01`）。
  - **`M4-IMPL-02`（六维融合评分与三大防单点失衡数学护栏，`balanced_math.py`）**：
    - `compute_balanced_score(dim_inputs, adjustments, *, max_dim_weight=0.25, max_single_penalty=8.0, max_toy_bonus=10.0)`；
    - 实现：① Iterative Cap 确保 `effective_weight <= max_dim_weight`；② 同类负向信号 `1.0 -> 0.5 -> 0.25` 衰减与单信号封顶、个人 Toy 原创提权封顶；③ `is_missing=True`（如 `NO_PUBLIC_REPO`）平滑重归一化并输出 `coverage_ratio`（如 `"4/6"`）（支撑 `M4-DEMO-02`）。
  - **`M4-IMPL-03`（硬门禁联动、五态防误杀路由与 `scoring.routed` 发布，`service.py`）**：上游或 `M3` 为 `QUARANTINE_RETRY` 时同步停驻 `QUARANTINE_RETRY`；其余按硬门禁/低分/灰区/过线路由并发布 `ScoringRouteEnvelope` + `scoring.routed`（支撑 `M4-DEMO-03`）。
  - **`M4-IMPL-04`（多维可视化前端组件，`SixDimRadar.tsx`, `AxisBubbleChart.tsx`, `WeightCapBar.tsx`）**：实现切轴气泡图、六维雷达图与有效权重上限校验条。

### REST 路由契约（前缀 `/api/m4`）
- `POST /api/m4/evaluate/{candidate_id}`、`GET /api/m4/routes`、`GET /api/m4/routes/{candidate_id}`
- `GET /api/m4/demos`、`POST /api/m4/demos/{scenario_id}`（运行 `M4-DEMO-01`、`M4-DEMO-02`、`M4-DEMO-03`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m4_scoring_router.py`）

| 用例编号 | 对齐需求 | 核心断言（含防偏科数学不变量验证） |
|---|---|---|
| `M4-TC-01` | `M4-DES-01`, `M4-FN-01` | `raw_level=3` 且假引证引号不在 `M2` 盲评原文中时，断言 `effective_level == 1` 且 `downgraded is True`；`M4-DEMO-01` 全绿 |
| `M4-TC-02` | `M4-DES-02`, `M4-FN-02` | 传入 `6` 维与 `4` 维（无仓 `is_missing=True`）两组输入，断言 `max(effective_weight) <= 0.2501` 且缺失维绝不按 0 分拉低总分；连续 3 个同类负向信号严格按 `1.0x / 0.5x / 0.25x` 衰减且单信号扣分 `<= 8`；原创提权 `<= 10` |
| `M4-TC-03` | `M4-DES-03`, `M4-FN-03` | 上游 `M3` 为 `QUARANTINE_RETRY` 时同步停驻；模拟 `HandoffBus.emit("forensics.completed")` 自动接单产出 `ScoringRouteEnvelope` 并发出 `scoring.routed`；`M4-DEMO-03` 全绿 |
| `M4-TC-04` | `M4-DES-04`, `M4-FN-04` | `M4-DEMO-02` 返回完整六维雷达数据、多轴气泡坐标与权重上限校验结果；`tsc --noEmit` 与 `vite build` 全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m4_scoring_router.py -v --tb=short
```
