# M4 实现与任务下发单：正交双轴评分与四路分流决策器

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M4`（`m4_scoring_router`）
- **前置依赖模块**：`M0`（信封与 LLM 网关）、只读消费 `M1/M2/M3` 产出的标准信封
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m4_scoring_router/**`（`__init__.py`, `rubric_analyzer.py`, `dual_axis_math.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m4_scoring_router/**`（`M4StudioPanel.tsx`, `QuadrantPlot.tsx`, `ScoreLedgerCard.tsx`, `api.ts`）
  - `tests/modules/test_m4_scoring_router.py`
  - 模块注册入口新增 `M4` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m3, m5..m8` 目录。

---

## 1. 接口签名与数据表契约（对齐 `M4-DES` / `M4-FN`）

- **专属表**：`m4_scoring_routes (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, route_decision TEXT NOT NULL, capability_score REAL, authenticity_confidence REAL, risk_tier TEXT, envelope_json TEXT NOT NULL, updated_at TEXT NOT NULL)`。
- **核心子组件契约（`ScoringRouterEngine.evaluate(...) -> ScoringRouteEnvelope`）**：
  - **`M4-IMPL-01`（原文引证强校验维度评估器，`rubric_analyzer.py`）**：逐维输出 `0..3` 档 `raw_level` 与 `evidence_quote`；运行时强制核验 `evidence_quote` 是否命中 `blind_eval_view.redacted_text`，无真引证的高档位强制降为 `effective_level=1, downgraded=True`（支撑 `M4-DEMO-01`）。
  - **`M4-IMPL-02`（正交双轴算分与置信度流水账，`dual_axis_math.py`）**：独立聚合 `capability_score (0..100)` 与带明细加减账单 `ConfidenceAdjustment[]` 的 `authenticity_confidence (0..100)`，严禁混成单一加权黑盒分（支撑 `M4-DEMO-02`）。
  - **`M4-IMPL-03`（防误杀五态分流器与网关容错隔离，`router.py`）**：确定性硬门禁命中进 `HARD_REJECTED`；双轴过线进 `EXAM_ELIGIBLE`；高能低信进 `PAUSED_GRAY_REVIEW`（绝不静默归零）；低匹配进 `ARCHIVED_LOW_FIT`；任何 `LLMTransientError` / 解析未就绪进 `QUARANTINE_RETRY`（支撑 `M4-DEMO-03`）。
- **REST 路由契约（前缀 `/api/m4`）**：
  - `POST /api/m4/evaluate/{candidate_id}`（聚合已有 `M1+M2+M3` 信封完成算分分流并落盘）
  - `GET /api/m4/routes`（支持按 `job_slug`, `route_decision`, `risk_tier` 过滤与双轴排序）、`GET /api/m4/routes/{candidate_id}`
  - `GET /api/m4/demos`、`POST /api/m4/demos/{scenario_id}`（执行 `M4-DEMO-01`、`M4-DEMO-02`、`M4-DEMO-03`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m4_scoring_router.py`）

| 用例编号 | 对齐需求 | 核心断言 |
|---|---|---|
| `M4-TC-01` | `M4-DES-01`, `M4-FN-01` | 传入 `raw_level=3` 但 `evidence_quote` 为空或不在原文中的评估输出，断言 `effective_level == 1` 且 `downgraded is True` |
| `M4-TC-02` | `M4-DES-02`, `M4-FN-02` | 双轴加权数学精度与 `ConfidenceAdjustment` 加减流水总和严格闭合；四类样本准确落入 `EXAM_ELIGIBLE`、`PAUSED_GRAY_REVIEW`、`HARD_REJECTED`、`ARCHIVED_LOW_FIT` |
| `M4-TC-03` | `M4-DES-03`, `M4-FN-03` | 注入抛 `LLMTransientError(503)` 的网关客户端，断言产出 `route_decision="QUARANTINE_RETRY"` 且绝不产生 `ARCHIVED_LOW_FIT`；`M4-DEMO-01..03` 与前端构建全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m4_scoring_router.py -v --tb=short
```
