# M3 设计文档：五探针静态真实性取证引擎与多路疑点弹药交接源

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 原子主张抽取与指标含水量三分类（兼容工程箭头量纲） | `M3-DES-01` | `M3-FN-01` / `M3-DEMO-01` | `M3-IMPL-01` / `M3-TC-01` |
| 五锚点工程伤疤指纹与空洞黑话比检测 | `M3-DES-02` | `M3-FN-02` / `M3-DEMO-01` | `M3-IMPL-02` / `M3-TC-02` |
| 全职时间线撞车与技术发布年代穿越检测 | `M3-DES-03` | `M3-FN-03` / `M3-DEMO-02` | `M3-IMPL-03` / `M3-TC-03` |
| `O(n)` MinHash LSH 去标题反套皮同质化聚类 | `M3-DES-04` | `M3-FN-04` / `M3-DEMO-02` | `M3-IMPL-04` / `M3-TC-04` |
| 本地 Git / 远端 GitHub 代码仓提交熵与 AST 空壳探针及多路交接 | `M3-DES-05` | `M3-FN-05` / `M3-DEMO-03` | `M3-IMPL-05` / `M3-TC-05` |

---

## 1. 模块定位与上下游交接耦合契约

- **核心职责**：纯客观静态取证与红方弹药工厂。自动承接 `M2` 盲审简历，结合 `M1` 岗位防伪标尺运行 **5 路确定性取证探针**，生成一处取证、四路下游共享消费的 `ForensicLedgerEnvelope`。
- **强依赖上游交接输入与事件订阅（Upstream Coupling）**：
  1. **订阅 `M0 HandoffBus` 的 `resume.parsed` 事件**（由 `M2` 在解析正常简历后发出，自动触发本模块接单）；
  2. 调用 `depot.require_parsed_resume(candidate_id, require_ok=True)`：仅读取 **`blind_eval_view`（脱敏正文、`time_spans`、`repo_urls`）**，严禁触碰 `identity_vault` 实名字段；若档案处于 `QUARANTINE_RETRY` 则由内核直接抛 `HandoffPreconditionError (HTTP 409)` 拒绝握手；
  3. 调用 `depot.require_blueprint(job_slug, version=parsed_env.blueprint_version)`：读取 **`M1` `BlueprintSnapshot`** 中的 `tech_release_catalog`（技术首发年月字典）与 `template_skeletons`（反套皮母版库）。
- **向下游输出的交接契约与耦合波及面（一处产出、四路下游强依赖）**：
  - 将 `ForensicLedgerEnvelope` 写入 `M0 EnvelopeDepot` 并发布 **`forensics.completed`** 事件：
    1. **自动触发 `M4`（双轴算分路由器）**：消费各项伤疤锚点、悬浮指标、年代穿越、套皮碰撞与空壳仓库标记，逐笔合成 `AuthenticityConfidence` 真实性置信度加减账单；
    2. **交接给 `M6`（三段式灰盒笔试）**：读取风险优先级最高的待核验主张与 `initial_hypotheses[]`，定制该候选人专属的模块 B「核心项目生产容错重构题」；
    3. **交接给 `M7`（红蓝对抗面试）**：读取 `initial_hypotheses[]` 作为 `TacticalPlanner` 五级剥洋葱的初始靶单，并读取 `FAKE_AGENT_STUB` 的精确 `file:line` 作为 `L5` 跨材料当面对质铁证；
    4. **交接给 `M8`（法庭级终审卷宗）**：填充三维供词对质矩阵的【简历原话主张】与【静态代码仓实证】两列。
- **明确不做什么（Non-Goals — 为什么内部逻辑与 `M4` 拆开）**：本模块只记录客观证据与疑点种子，**绝不打能力总分、绝不设淘汰阈值**，保证取证算法升级不耦合算分公式，调及格线也无需重跑耗时 AST/Git 探针。

---

## 2. 核心架构机制设计

### M3-DES-01：原子主张抽取与指标含水量三分类
- 将盲评文本按项目段落拆为带原文引号的 `Claim`，区分 `VANITY_COUNT`（凑数计数）、`UNANCHORED_RATIO`（无基线悬浮百分比 → 生成 `HYP_UNANCHORED_METRIC`）与 `ANCHORED_ENGINEERING_METRIC`（原生识别 `8TPS->16TPS`、`110GB -> 30GB`、`10min 缩至 84s`、`P99 820ms→140ms`、`Recall@5 61%->84%` 等带基线硬指标）。

### M3-DES-02：五锚点工程伤疤指纹（Engineering Scar Fingerprint）
- 核查亲历者五锚点（硬约束量级、方案选 A 弃 B 取舍、线上坏例兜底、个人代码职责边界、机制到结果因果链）并统计空洞黑话词频；缺伤疤高调主张自动生成边界追问假设。

### M3-DES-03：时空一致性与技术年代穿越探针
- 检测两段全职经历 `>= 2` 个月撞车（`TIMELINE_OVERLAP`）；对照 `M1` `tech_release_catalog`，若已结项项目结束年月（含 1 个月宽限）早于技术首发年月（如 `2023.05` 结项却声称使用 `MCP` 或 `DeepSeek-R1`），产出 `CRITICAL` 级 `HYP_TECH_ANACHRONISM`。

### M3-DES-04：`O(n)` MinHash LSH 去标题反套皮聚类
- 剥离项目包装标题，提取技术栈词元与架构 3-gram 骨架，经 64 置换 MinHash + `16×4` bands LSH 桶（私有表 `m3_project_skeletons`, `m3_lsh_buckets`）同时比对历史候选人池与 `M1` 套皮母版库，命中标 `HOMOGENEOUS_CLUSTER`（仅作追问与置信度信号，绝不硬淘汰）。

### M3-DES-05：代码仓提交熵与 AST 空壳探针及交接发布
- 审计本地/公开 Git 仓库提交时间跨度（`<= 24h` 单次打包上传标 `ONE_SHOT_DUMP`）与 Python `ast`（无模型/HTTP 调用且核心函数仅返回静态字典或 `pass` 标 `FAKE_AGENT_STUB` 并记录 `file:line`）；封存信封入 `M0 EnvelopeDepot` 并发射 `forensics.completed`。

```mermaid
flowchart LR
    Up["M0 EnvelopeDepot 前置握手:\nM1 BlueprintSnapshot + M2 BlindEvalView(OK)"] --> Engine["M3 五探针静态取证引擎\n指标 | 伤疤 | 时空 | LSH | Git+AST"]
    Engine -->|"publish(ForensicLedgerEnvelope)\n+ emit(forensics.completed)"| Depot["M0 EnvelopeDepot & HandoffBus"]
    Depot -->|"自动级联触发"| M4["M4 双轴算分置信度账单"]
    Depot -.->|"按需拉取疑点与行号锚点"| Downstream["M6 模块B出题 | M7 五级追问对质 | M8 终审证据列"]
```
