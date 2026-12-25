# M8 实现与任务下发单：候选人三关对比终审报告与招聘漏斗

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M8`（`m8_executive_dossier`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `envelopes`）+ 通过 `M0 EnvelopeDepot` 纯只读汇聚 **`M1..M7` 全部七类交接信封**，并订阅 **`exam.graded`** 与 **`interview.completed`** 事件自动触发合成（严禁直接 `import m1..m7` 或反向写任何上游表！）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m8_executive_dossier/**`（`__init__.py`, `synthesizer.py`, `funnel_stats.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m8_executive_dossier/**`（`M8StudioPanel.tsx`, `ExecutiveDossierDialog.tsx`, `FunnelBar.tsx`, `api.ts`）
  - `tests/modules/test_m8_executive_dossier.py`
  - 模块注册入口新增 `M8` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m7` 目录。

---

## 1. 接口签名与全链路交接收口契约（对齐 `M8-DES` / `M8-FN`）

- **专属私有表**：`m8_executive_dossiers (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, verdict_tier TEXT NOT NULL, verified_capability_score REAL NOT NULL, authenticity_confidence REAL NOT NULL, envelope_json TEXT NOT NULL, generated_at TEXT NOT NULL)`。
- **事件订阅与七路信封汇聚服务（`DossierService(kernel, depot, handoff_bus)`）**：
  - 在 `mount(...)` 时同时注册两条自动收口订阅：
    1. **`handoff_bus.subscribe("exam.graded", "M8", service.on_stage_progressed)`**（刷新笔试后阶段性卷宗）；
    2. **`handoff_bus.subscribe("interview.completed", "M8", service.on_stage_progressed)`**（自动合成完整终审卷宗！）。
  - **三项主干实现契约**：
    - **`M8-IMPL-01`（七路信封只读拉取、水分挤压差值与五档终审定性合成器，`synthesizer.py`, `service.py`）**：从 `EnvelopeDepot` 拉取 `blueprint`、`parsed`、`forensic`、`scoring`、`exam`、`interview` 信封，计算 `water_squeezed_delta = claimed_balanced_score - verified_capability_score` 并汇聚 `product_ux_summary`、`oss_originality_summary`、`focus_violation_level`、五档 `verdict_tier` 与 `ai_usage_profile`，落盘并写入 `depot.publish_envelope("ExecutiveDossierEnvelope", ...)` + `handoff_bus.emit("dossier.synthesized", "M8", candidate_id)`（支撑 `M8-DEMO-01`、`M8-DEMO-02`、`M8-DEMO-03`）。
    - **`M8-IMPL-02`（跨三关主张对质矩阵、三大决定性切片与原生 `<dialog>` 卷宗，`synthesizer.py`, `ExecutiveDossierDialog.tsx`）**：绑定 `M3/M6/M7` 源信封锚点组装 `claim_reality_matrix[]`、按判别优先级取 Top-3 `decisive_moments[]` 与 2~3 条 `final_round_ammo[]`。
    - **`M8-IMPL-03`（半程阶段档案优雅降级与 `EnvelopeDepot` 全局闭合转化漏斗聚合，`funnel_stats.py`, `M8StudioPanel.tsx`）**：对仅走完初筛或笔试的档案诚实标注未考环节零崩溃，并直接基于 `EnvelopeDepot` 聚合 `M2 -> M8` 各阶段与异常隔离分支的严格闭合人数漏斗。

### REST 路由契约（前缀 `/api/m8`）
- `POST /api/m8/synthesize/{candidate_id}`、`GET /api/m8/dossiers`、`GET /api/m8/dossiers/{candidate_id}`
- `GET /api/m8/funnel-overview`
- `GET /api/m8/demos`、`POST /api/m8/demos/{scenario_id}`（执行 `M8-DEMO-01`、`M8-DEMO-02`、`M8-DEMO-03` 三类候选人全信封链合龙合成）

---

## 2. 自动化测试矩阵（`tests/modules/test_m8_executive_dossier.py`）

| 用例编号 | 对齐需求 | 核心断言（含 `M1..M7 -> M8` 全链路自动汇聚验证） |
|---|---|---|
| `M8-TC-01` | `M8-DES-01`, `M8-FN-01` | 向 `EnvelopeDepot` 放入三类候选人的 `M1..M7` 完整信封链并触发 `HandoffBus.emit("interview.completed")`，验证 `M8` 自动接单分别合成 `STRONG_RECOMMEND` (`GENUINE_AI_DRIVER`)、`RECOMMEND_DOWNGRADED` (`water_squeezed_delta >= 15`)、`REJECT_FABRICATION` (`HIGH_RISK_FAB_OR_COPILOT`) |
| `M8-TC-02` | `M8-DES-02`, `M8-FN-02` | `claim_reality_matrix` 准确串联 `M3` 主张、`M6` 笔试供词与 `M7` 面试对质结论；`decisive_moments` 最多 3 条且按优先级排序；`final_round_ammo` 含 2~3 条针对性终面问题；`ExecutiveDossierDialog` 原生 `<dialog>` 合规 |
| `M8-TC-03` | `M8-DES-03`, `M8-FN-03` | 仅在 `EnvelopeDepot` 存在 `M1+M2+M4` 未进笔试的档案调用合成零崩溃并诚实标注未考阶段；`/api/m8/funnel-overview` 各阶段与异常分支计数严格闭合；`M8-DEMO-01..03` 与全仓 `M0..M8` 端到端级联集成回归全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m8_executive_dossier.py -v --tb=short
```
