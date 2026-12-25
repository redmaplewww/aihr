# M10 实现与任务下发单：筛查经验观察与自进化引擎

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M10`（`m10_evolution_observer`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `llm_gateway`, `envelopes`）+ 通过 `M0` 订阅 `forensics.completed`、`scoring.routed`、`exam.graded`、`interview.completed`、`dossier.synthesized`、`invitation.updated`，并调用 `M0 depot.query_knowledge(...)`（严禁直接 `import m1..m9`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m10_evolution_observer/**`（`__init__.py`, `observer.py`, `synthesizer.py`, `shadow_backtest.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m10_evolution_observer/**`（`M10StudioPanel.tsx`, `ProposalReviewDialog.tsx`, `api.ts`）
  - `tests/modules/test_m10_evolution_observer.py`
  - 模块注册入口新增 `M10` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m9` 目录。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M10-DES` / `M10-FN`）

- **专属私有表**：
  - `m10_observations (obs_id TEXT PRIMARY KEY, source_type TEXT NOT NULL, candidate_id TEXT NOT NULL, job_slug TEXT NOT NULL, signal_summary TEXT NOT NULL, evidence_json TEXT NOT NULL, created_at TEXT NOT NULL)`
  - `m10_rule_proposals (proposal_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, target_stage TEXT NOT NULL, title TEXT NOT NULL, judgment_guide TEXT NOT NULL, examples_json TEXT NOT NULL, backtest_json TEXT, status TEXT NOT NULL, created_at TEXT NOT NULL)`
  - `m10_active_rules (rule_id TEXT NOT NULL, version INTEGER NOT NULL, job_slug TEXT NOT NULL, target_stage TEXT NOT NULL, status TEXT NOT NULL, envelope_json TEXT NOT NULL, updated_at TEXT NOT NULL, PRIMARY KEY (rule_id, version))`
  - `m10_shadow_runs (run_id TEXT PRIMARY KEY, proposal_id TEXT NOT NULL, caught_risk_count INTEGER NOT NULL, gold_false_positive_rate REAL NOT NULL, sample_size INTEGER NOT NULL, detail_json TEXT NOT NULL, created_at TEXT NOT NULL)`
- **端口注册与事件订阅（`EvolutionObserverService(kernel, depot, handoff_bus, gateway)`）**：
  - `mount(...)` 时调用：
    - `depot.register_evolution_rule_port(service.get_active_rules)`
    - 订阅 `forensics.completed`、`scoring.routed`、`exam.graded`、`interview.completed`、`dossier.synthesized`、`invitation.updated`。
- **四项实现契约**：
  - **`M10-IMPL-01`（静默观察采集器，`observer.py`）**：捕获 `M3 observation_candidates`、初筛与实测分差背离（默认 `abs(delta) >= 20`）及人工纠偏事件落盘 `m10_observations`（支撑 `M10-DEMO-01`）。
  - **`M10-IMPL-02`（LLM 批量归纳合成提案，`synthesizer.py`）**：`synthesize_proposals(job_slug: str | None = None, *, min_samples: int = 3)` 调 LLM 归纳生成 `m10_rule_proposals`（LLM 故障时抛 `LLMTransientError` 不造假提案）。
  - **`M10-IMPL-03`（基于 `M9` 优质标杆库的影子回放，`shadow_backtest.py`）**：`run_shadow_backtest(proposal_id: str)` 调 `depot.query_knowledge(..., asset_types=["CANDIDATE_RESUME", "GOLD_BENCHMARK_RESUME"])`，计算 `caught_risk_count` 与 `gold_false_positive_rate`（`> 0` 时标记 `RED_CARD_FP_RISK`）（支撑 `M10-DEMO-02`）。
  - **`M10-IMPL-04`（人工审批上线、版本热注入与回滚，`service.py`）**：`approve_proposal(proposal_id, approved_by)`、`rollback_rule(rule_id, target_version)` 原子写入 `m10_active_rules`、`depot.publish_envelope("EvolutionRuleEnvelope", ...)` 与 `handoff_bus.emit("evolution.rule_published", "M10", rule_id)`（支撑 `M10-DEMO-03`）。

### REST 路由契约（前缀 `/api/m10`）
- `GET /api/m10/observations`
- `POST /api/m10/synthesize`、`GET /api/m10/proposals`
- `POST /api/m10/proposals/{proposal_id}/backtest`
- `POST /api/m10/proposals/{proposal_id}/approve`、`POST /api/m10/proposals/{proposal_id}/reject`
- `GET /api/m10/rules`、`POST /api/m10/rules/{rule_id}/rollback`、`POST /api/m10/rules/{rule_id}/disable`
- `GET /api/m10/demos`、`POST /api/m10/demos/{scenario_id}`（运行 `M10-DEMO-01`、`M10-DEMO-02`、`M10-DEMO-03`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m10_evolution_observer.py`）

| 用例编号 | 对齐需求 | 核心断言（含通过 `M0 EvolutionRulePort` 热注入验证） |
|---|---|---|
| `M10-TC-01` | `M10-DES-01`, `M10-FN-01` | 模拟 `M3` `forensics.completed` 携带 `observation_candidates` 与 `M4/M7` 大分差事件，验证 `m10_observations` 自动落库采集 |
| `M10-TC-02` | `M10-DES-02`, `M10-FN-02` | 批次样本不足时不强制产出假提案；样本充足调用 LLM 归纳正确产出结构化草案且未审批前 `depot.get_active_evolution_rules` 不含该规则；`M10-DEMO-01` 全绿 |
| `M10-TC-03` | `M10-DES-03`, `M10-FN-03` | 在 `M9` 优质标杆库上影子回测粗糙规则，精准产出 `gold_false_positive_rate > 0` 与红牌风险标 `RED_CARD_FP_RISK`；`M10-DEMO-02` 全绿 |
| `M10-TC-04` | `M10-DES-04`, `M10-FN-04` | 批准上线后 **`depot.get_active_evolution_rules` 立即可见且发出 `evolution.rule_published`**；回滚后生效列表立即退回上一版本；`M10-DEMO-03` 与前端构建全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m10_evolution_observer.py -v --tb=short
```
