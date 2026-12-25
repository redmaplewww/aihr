# M3 实现与任务下发单：五探针静态真实性取证引擎与多路疑点交接

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M3`（`m3_static_forensics`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `envelopes`）+ 通过 `M0 EnvelopeDepot` 强依赖消费 **`M1` `BlueprintSnapshot`** 与 **`M2` `ParsedResumeEnvelope`**，并订阅 `M2` 发布的 **`resume.parsed`** 事件（严禁直接 `import m1_* / m2_*`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m3_static_forensics/**`（`__init__.py`, `claims_metrics.py`, `timeline_probe.py`, `lsh_homogeneity.py`, `repo_ast_probe.py`, `engine.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m3_static_forensics/**`（`M3StudioPanel.tsx`, `ForensicProbeCards.tsx`, `api.ts`）
  - `tests/modules/test_m3_static_forensics.py`
  - 模块注册入口新增 `M3` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1, m2, m4..m8` 目录。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M3-DES` / `M3-FN`）

- **专属私有表**：
  - `m3_forensic_ledgers (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, envelope_json TEXT NOT NULL, created_at TEXT NOT NULL)`
  - `m3_project_skeletons` 与 `m3_lsh_buckets`（64-perm, 16×4 bands LSH 桶索引表）
- **交接服务与事件订阅契约（`ForensicsService(kernel, depot, handoff_bus)`）**：
  - 在 `mount(...)` 时调用 **`handoff_bus.subscribe("resume.parsed", "M3", service.on_resume_parsed)`**，实现 `M2 -> M3` 自动接单！
  - `inspect_candidate(candidate_id: str, *, cascade: bool = True) -> ForensicLedgerEnvelope`：
    1. 调 `parsed_env = depot.require_parsed_resume(candidate_id, require_ok=True)`（若为 `QUARANTINE_RETRY` 直接抛 `HandoffPreconditionError` -> HTTP `409`）；
    2. 调 `blueprint = depot.require_blueprint(parsed_env.job_slug, version=parsed_env.blueprint_version)`；
    3. 依次运行下述五枚探针产出 `ForensicLedgerEnvelope`，写入 `m3_forensic_ledgers` 并调用 **`depot.publish_envelope(...)` + `handoff_bus.emit("forensics.completed", "M3", candidate_id, cascade=cascade)`**（推动下游 `M4` 自动接单，并供 `M6/M7/M8` 拉取）：
       - **`M3-IMPL-01`（指标含水量三级分类，`claims_metrics.py`）**：区分 `ANCHORED_ENGINEERING_METRIC`、`UNANCHORED_RATIO`（产出 `HYP_UNANCHORED_METRIC`）与 `VANITY_COUNT`。
       - **`M3-IMPL-02`（五锚点工程伤疤与黑话泡沫检测，`claims_metrics.py`）**：扫描 5 类工程伤疤锚点与黑话密度，共同支撑 `M3-DEMO-01`。
       - **`M3-IMPL-03`（履历重叠与技术年代穿越探针，`timeline_probe.py`）**：对照 `blueprint.tech_release_catalog` 检出 `>=2` 个月双全职重叠与 `TECH_ANACHRONISM`。
       - **`M3-IMPL-04`（64-perm MinHash LSH 反套皮聚类，`lsh_homogeneity.py`）**：去标题后做 16×4 bands LSH 碰撞检测 `HOMOGENEOUS_CLUSTER`，与 `M3-IMPL-03` 共同支撑 `M3-DEMO-02`。
       - **`M3-IMPL-05`（Git 提交熵与 Python AST 假 Agent 深潜探针，`repo_ast_probe.py`）**：检出 `ONE_SHOT_DUMP` 与精确到 `file:line` 的 `FAKE_AGENT_STUB`，支撑 `M3-DEMO-03`。

### REST 路由契约（前缀 `/api/m3`）
- `POST /api/m3/inspect/{candidate_id}`、`POST /api/m3/inspect-adhoc`（沙盘即时盲评段落试验）
- `GET /api/m3/ledgers`、`GET /api/m3/ledgers/{candidate_id}`
- `GET /api/m3/demos`、`POST /api/m3/demos/{scenario_id}`（真实运行 `M3-DEMO-01`、`M3-DEMO-02`、`M3-DEMO-03`，返回四段式 `DemoRunResult`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m3_static_forensics.py`）

| 用例编号 | 对齐需求 | 核心断言（含 `M1/M2 -> M3 -> 下游` 交接验证） |
|---|---|---|
| `M3-TC-01` | `M3-DES-01`, `M3-FN-01` | `8TPS->16TPS`、`110GB -> 30GB`、`10min 缩至 84s`、`P99 820ms→140ms` 全判为 `ANCHORED_ENGINEERING_METRIC`；悬浮“提升 50%”判为 `UNANCHORED_RATIO` 并生成 `HYP_UNANCHORED_METRIC` |
| `M3-TC-02` | `M3-DES-02`, `M3-FN-02` | 准确识别 5 类工程伤疤锚点与黑话计数；向 `EnvelopeDepot` 放入 `QUARANTINE_RETRY` 简历后调 `/api/m3/inspect/{cid}` 必返回 HTTP `409` 前置阻断 |
| `M3-TC-03` | `M3-DES-03`, `M3-FN-03` | 对照 `EnvelopeDepot` 中 `M1` 快照的 `tech_release_catalog`，精准检出 `>=2` 个月双全职重叠与 `2023.01-2023.05` 使用 `MCP/DeepSeek-R1` 的 `TECH_ANACHRONISM` |
| `M3-TC-04` | `M3-DES-04`, `M3-FN-04` | 换标题同骨架教程项目被 64-perm LSH 聚入 `HOMOGENEOUS_CLUSTER`，差异化真实工程项目零误报 |
| `M3-TC-05` | `M3-DES-05`, `M3-FN-05` | `tmp_path` 双真实 Git 仓库对比检出 `ONE_SHOT_DUMP + FAKE_AGENT_STUB`（含精确行号）；**模拟 `HandoffBus.emit("resume.parsed")` 验证 `M3` 自动接单并将 `ForensicLedgerEnvelope` 写入 `EnvelopeDepot` 发出 `forensics.completed`**；`M3-DEMO-01..03` 全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m3_static_forensics.py -v --tb=short
```
