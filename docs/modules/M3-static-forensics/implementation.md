# M3 实现与任务下发单：五重静态真实性取证引擎

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M3`（`m3_static_forensics`）
- **前置依赖模块**：`M0`（信封契约与 SQLite 内核）；通过只读信封消费 `BlueprintSnapshot` 与 `ParsedResumeEnvelope`
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m3_static_forensics/**`（`__init__.py`, `claims_metrics.py`, `timeline_probe.py`, `lsh_homogeneity.py`, `repo_ast_probe.py`, `engine.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m3_static_forensics/**`（`M3StudioPanel.tsx`, `ForensicProbeCards.tsx`, `api.ts`）
  - `tests/modules/test_m3_static_forensics.py`
  - 模块注册入口新增 `M3` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1, m2, m4..m8` 目录。

---

## 1. 接口签名与数据表契约（对齐 `M3-DES` / `M3-FN`）

- **专属表**：
  - `m3_forensic_ledgers (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, envelope_json TEXT NOT NULL, created_at TEXT NOT NULL)`
  - `m3_project_skeletons` 与 `m3_lsh_buckets`（64-perm, 16×4 bands LSH 索引表）
- **五探针子模块契约（`StaticForensicsEngine.inspect(parsed_env, blueprint) -> ForensicLedgerEnvelope`）**：
  - **`M3-IMPL-01`（指标含水量三级分类，`claims_metrics.py`）**：区分 `ANCHORED_ENGINEERING_METRIC`（带前后基线）、`UNANCHORED_RATIO`（悬浮百分比，自动生成 `HYP_UNANCHORED_METRIC`）与普通计数。
  - **`M3-IMPL-02`（五锚点工程伤疤与黑话泡沫检测，`claims_metrics.py`）**：扫描约束/取舍/坏例/个人边界/因果 5 类伤疤锚点并统计空洞黑话密度，共同支撑 `M3-DEMO-01`。
  - **`M3-IMPL-03`（履历时间轴重叠与技术年代穿越探针，`timeline_probe.py`）**：对照 `blueprint.tech_release_catalog` 检出 `>=2` 个月双全职重叠与 `TECH_ANACHRONISM`。
  - **`M3-IMPL-04`（64-perm MinHash LSH 反套皮同质化聚类，`lsh_homogeneity.py`）**：去项目名后对技术骨架做 16×4 bands LSH 碰撞检测 `HOMOGENEOUS_CLUSTER`，与 `M3-IMPL-03` 共同支撑 `M3-DEMO-02`。
  - **`M3-IMPL-05`（Git 提交熵与 Python AST 假 Agent 深潜探针，`repo_ast_probe.py`）**：审计提交时间跨度（抓 `ONE_SHOT_DUMP`）与 AST 静态返回桩（抓 `FAKE_AGENT_STUB` 精确文件行号），支撑 `M3-DEMO-03`。
- **REST 路由契约（前缀 `/api/m3`）**：
  - `POST /api/m3/inspect/{candidate_id}`（读取 `M2` 信封与 `M1` 快照执行五重取证并持久化 `ForensicLedgerEnvelope`）
  - `POST /api/m3/inspect-adhoc`（支持在工作室直接粘贴盲评文本做单模块即时试验，无需前置走完 `M2` 上传）
  - `GET /api/m3/ledgers`、`GET /api/m3/ledgers/{candidate_id}`
  - `GET /api/m3/demos`、`POST /api/m3/demos/{scenario_id}`（真实运行 `M3-DEMO-01`、`M3-DEMO-02`、`M3-DEMO-03`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m3_static_forensics.py`）

| 用例编号 | 对齐需求 | 核心断言 |
|---|---|---|
| `M3-TC-01` | `M3-DES-01`, `M3-FN-01` | `8TPS->16TPS`、`110GB -> 30GB`、`耗时从 10min 缩至 84s`、`P99 820ms→140ms` 全判为 `ANCHORED_ENGINEERING_METRIC`；孤立“提升 50%”判为 `UNANCHORED_RATIO` 并产出 `HYP_UNANCHORED_METRIC` |
| `M3-TC-02` | `M3-DES-02`, `M3-FN-02` | 准确识别 5 类工程伤疤锚点并统计空洞黑话计数，缺伤疤项目自动产出边界追问假设 |
| `M3-TC-03` | `M3-DES-03`, `M3-FN-03` | 检出 `>= 2` 个月双全职重叠，以及 `2023.01-2023.06` 结项项目使用 `MCP` / `DeepSeek-R1` 的 `TECH_ANACHRONISM` |
| `M3-TC-04` | `M3-DES-04`, `M3-FN-04` | 标题完全不同但骨架雷同的教程项目被 64-perm LSH 聚入 `HOMOGENEOUS_CLUSTER`；差异化真实工程项目零误报 |
| `M3-TC-05` | `M3-DES-05`, `M3-FN-05` | 在 `tmp_path` 创建两个真实 Git 仓库：单次 commit 静态 dict 仓库检出 `ONE_SHOT_DUMP` + `FAKE_AGENT_STUB`（含精确行号），多日迭代仓库获 `VERIFIED`；`M3-DEMO-01..03` 全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m3_static_forensics.py -v --tb=short
```
