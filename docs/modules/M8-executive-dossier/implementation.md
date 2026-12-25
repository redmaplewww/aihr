# M8 实现与任务下发单：法庭级三维验真终审卷宗与全局漏斗看板

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M8`（`m8_executive_dossier`）
- **前置依赖模块**：`M0`（信封契约与 SQLite 内核）；纯只读汇聚 `M1..M7` 已持久化的信封快照
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m8_executive_dossier/**`（`__init__.py`, `synthesizer.py`, `funnel_stats.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m8_executive_dossier/**`（`M8StudioPanel.tsx`, `ExecutiveDossierDialog.tsx`, `FunnelBar.tsx`, `api.ts`）
  - `tests/modules/test_m8_executive_dossier.py`
  - 模块注册入口新增 `M8` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m7` 目录（严禁反向写上游任何表！）。

---

## 1. 接口签名与数据表契约（对齐 `M8-DES` / `M8-FN`）

- **专属表**：`m8_executive_dossiers (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, verdict_tier TEXT NOT NULL, verified_capability_score REAL NOT NULL, authenticity_confidence REAL NOT NULL, envelope_json TEXT NOT NULL, generated_at TEXT NOT NULL)`。
- **三项主干实现契约**：
  - **`M8-IMPL-01`（五档终审定性、水分挤压差值与 AI 协同画像合成器，`synthesizer.py`）**：`DossierSynthesizer.synthesize(...) -> ExecutiveDossierEnvelope`，精准计算 `water_squeezed_delta = claimed_capability_score - verified_capability_score`、五档 `verdict_tier` 与 `ai_usage_profile`（支撑 `M8-DEMO-01`、`M8-DEMO-02`、`M8-DEMO-03`）。
  - **`M8-IMPL-02`（法庭级三维主张对质矩阵、三大决定性切片与原生 `<dialog>` 卷宗，`synthesizer.py`, `ExecutiveDossierDialog.tsx`）**：组装 `claim_reality_matrix[]`（简历主张 × 代码/笔试实测 × 面试逼问供词）、按判别权重排序的 Top-3 `decisive_moments[]` 与 2~3 条 `final_round_ammo[]`。
  - **`M8-IMPL-03`（残缺阶段容错合成与全局全链路转化漏斗聚合，`funnel_stats.py`, `M8StudioPanel.tsx`）**：对尚未进入笔试/面试的候选人诚实标注未考阶段零崩溃，并聚合从简历入库到推荐终面的全链路闭合计数看板。
- **REST 路由契约（前缀 `/api/m8`）**：
  - `POST /api/m8/synthesize/{candidate_id}`、`GET /api/m8/dossiers`、`GET /api/m8/dossiers/{candidate_id}`
  - `GET /api/m8/funnel-overview`
  - `GET /api/m8/demos`、`POST /api/m8/demos/{scenario_id}`（执行 `M8-DEMO-01`、`M8-DEMO-02`、`M8-DEMO-03` 三类典型候选人全信封合成）

---

## 2. 自动化测试矩阵（`tests/modules/test_m8_executive_dossier.py`）

| 用例编号 | 对齐需求 | 核心断言 |
|---|---|---|
| `M8-TC-01` | `M8-DES-01`, `M8-FN-01` | 三类典型完整信封链分别准确合成 `STRONG_RECOMMEND` (`GENUINE_AI_DRIVER`)、`RECOMMEND_DOWNGRADED` (`water_squeezed_delta >= 15`)、`REJECT_FABRICATION` (`HIGH_RISK_FAB_OR_COPILOT`) |
| `M8-TC-02` | `M8-DES-02`, `M8-FN-02` | 校验 `claim_reality_matrix` 非空、`decisive_moments` 最多 3 条且按判别优先级排序、`final_round_ammo` 含 2~3 条针对性终面追问；`ExecutiveDossierDialog` 原生 `<dialog>` 合规 |
| `M8-TC-03` | `M8-DES-03`, `M8-FN-03` | 仅完成 `M2+M4` 未进笔试的档案调用合成不崩溃并诚实标注未考阶段；`/api/m8/funnel-overview` 各阶段计数闭合；`M8-DEMO-01..03` 与全仓 `M0..M8` 联合回归全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m8_executive_dossier.py -v --tb=short
```
