# M3 设计文档：五重静态真实性取证引擎（纯客观取证层）

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 原子主张抽取与指标含水量三分类（兼容工程箭头量纲） | `M3-DES-01` | `M3-FN-01` / `M3-DEMO-01` | `M3-IMPL-01` / `M3-TC-01` |
| 五锚点工程伤疤指纹与空洞黑话比检测 | `M3-DES-02` | `M3-FN-02` / `M3-DEMO-01` | `M3-IMPL-02` / `M3-TC-02` |
| 全职时间线撞车与技术发布年代穿越检测 | `M3-DES-03` | `M3-FN-03` / `M3-DEMO-02` | `M3-IMPL-03` / `M3-TC-03` |
| `O(n)` MinHash LSH 去标题反套皮同质化聚类 | `M3-DES-04` | `M3-FN-04` / `M3-DEMO-02` | `M3-IMPL-04` / `M3-TC-04` |
| 本地 Git / 远端 GitHub 代码仓提交熵与 AST 空壳探针 | `M3-DES-05` | `M3-FN-05` / `M3-DEMO-03` | `M3-IMPL-05` / `M3-TC-05` |

---

## 1. 模块定位与严格边界

- **职责**：消费 `M1` 的 `BlueprintSnapshot`（获取技术发布时间表与套皮模板库）与 `M2` 的 `ParsedResumeEnvelope`（仅处理 `parse_status == "OK"` 的盲评文本与仓库外链），独立执行 **5 路客观取证探针**，产出只读 `ForensicLedgerEnvelope`（含原子主张、外部实证与初始攻击疑点 `HYP-*`）。
- **明确不做什么（Non-Goals — 为什么与 `M4` 拆开）**：
  - **绝不打总分、绝不设淘汰阈值、绝不执行业务分流**！取证层只回答“客观证据链发现了什么事实与疑点”，至于“命中同质化扣多少置信度、多少分进灰区”完全交由下游 `M4` 评分路由模块决定，实现“取证探针升级不影响算分策略、调整及格线无需重跑耗时取证”。

---

## 2. 核心架构机制设计

### M3-DES-01：原子主张抽取与指标含水量三分类
- 将盲评文本按段落/项目拆为绑定原文引号的 `Claim`，并对数字表达式做上下文联合分类：
  1. `VANITY_COUNT`（凑数型：如“3 个模块、2 万行代码”）；
  2. `UNANCHORED_RATIO`（无基线悬浮比例：如“准确率提升 45%”却无基线、无测试集规模、无技术机制 → 生成 `HYP_UNANCHORED_METRIC`）；
  3. `ANCHORED_ENGINEERING_METRIC`（硬核工程指标：原生支持 `8TPS->16TPS`、`8 TPS → 16 TPS`、`110GB -> 30GB`、`10min 缩至 84s`、`P99 820ms→140ms`、`Recall@5 61%->84%（12万文档集）` 等前后对比写法）。

### M3-DES-02：五锚点工程伤疤指纹（Engineering Scar Fingerprint）
- 逐项目核查五项亲历者特征：① 硬约束/规模量级；② 方案取舍（选 A 弃 B 原因）；③ 线上坏例/故障兜底；④ 个人职责边界（区分“独立负责/亲手实现”与“参与/协同”）；⑤ 机制到结果的因果闭环。同时统计修饰黑话词频。

### M3-DES-03：时空一致性与技术年代穿越探针
- 归一化解析 `YYYY.MM - YYYY.MM` 区间，检测两段不同主体全职经历 `>= 2` 个月撞车（`TIMELINE_OVERLAP`）。
- 对照 `BlueprintSnapshot.tech_release_catalog`：若已结项项目的结束时间（加 1 个月宽限期）仍早于某技术首发年月（如在 `2023.01 - 2023.05` 项目中声称使用 `MCP` 或 `DeepSeek-R1`），生成 `CRITICAL` 级 `HYP_TECH_ANACHRONISM`。

### M3-DES-04：`O(n)` MinHash LSH 去标题反套皮聚类
- 彻底剥离项目标题，提取 `(业务域词 + 归一化技术栈词元 + 架构流骨架 3-gram shingles)`，通过 64 置换 MinHash + `16 bands × 4 rows` LSH 桶索引（存入专属表 `m3_project_skeletons` 与 `m3_lsh_buckets`），同时匹配候选人池与蓝图内置套皮母版库，命中仅打标 `HOMOGENEOUS_CLUSTER` 并产出剥离公共骨架的追问种子。

### M3-DES-05：代码仓提交熵与 AST 空壳探针
- 支持本地 Git 仓库路径（`file://` 或本地目录）与 GitHub URL（网络不可达时优雅标记 `UNREACHABLE` 不报错）：
  - 检查 `fork` 属性与提交时间跨度（`<= 24h` 单次打包上传标 `ONE_SHOT_DUMP`）；
  - 扫描依赖文件与 Python `ast`：若声称多智能体/状态机/RAG 却无任何模型/HTTP 调用依赖且核心函数仅为静态字面量返回或 `pass` 空桩，打标 `FAKE_AGENT_STUB` 并精确记录 `file:line` 供 `M7` 面试当面对质。

```mermaid
flowchart TD
    In["M2 ParsedResumeEnvelope\n+ M1 BlueprintSnapshot"] --> C["主张抽取器"]
    C --> P1["探针1: 指标含水量"] & P2["探针2: 五锚点伤疤"] & P3["探针3: 时空与年代穿越"] & P4["探针4: MinHash LSH 反套皮"]
    In --> P5["探针5: Git 提交熵 & AST 空壳探针"]
    P1 & P2 & P3 & P4 & P5 --> Out["ForensicLedgerEnvelope\n(claims + proofs + anomalies + initial_hypotheses)"]
```
