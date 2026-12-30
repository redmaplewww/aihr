# M4 设计文档：六维均衡打分与初筛分流

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 简历原文引证强校验与“无原话引用自动降档”护栏 | `M4-DES-01` | `M4-FN-01` / `M4-DEMO-01` | `M4-IMPL-01` / `M4-TC-01` |
| 六维多维融合评分模型与三大防单点失衡数学护栏 | `M4-DES-02` | `M4-FN-02` / `M4-DEMO-02` | `M4-IMPL-02` / `M4-TC-02` |
| 硬门禁端口联动、五态防误杀路由与向 `M5/M8/M10` 自动交接 | `M4-DES-03` | `M4-FN-03` / `M4-DEMO-03` | `M4-IMPL-03` / `M4-TC-03` |
| 多维可视化总览（六维雷达 + 切轴分布气泡 + 单项权重上限校验条） | `M4-DES-04` | `M4-FN-04` / `M4-DEMO-02` | `M4-IMPL-04` / `M4-TC-04` |

---

## 1. 模块定位与上下游交接耦合契约

- **核心职责**：初筛阶段的**多维均衡裁判所与分流中枢**。因为 `M3` 新增了知识库标杆对比、个人 Toy 提权/开源 Diff、轻量化 AgentOPS 以及 Docker 盲盒真实用户测试，原有简单的二维“能力×真实性”四象限已不足以公正衡量候选人，也容易导致某一项权重过高一票扭曲总分。本模块升级为 **六维融合评分模型 + 三道防偏科硬护栏**。
- **强依赖上游交接输入与事件订阅**：
  1. 订阅 `M0 HandoffBus` 的 **`forensics.completed`** 事件；
  2. 消费 **`M1` `BlueprintSnapshot`** 与 **`HardGateEvaluatorPort`**（六维权重、单项封顶 `<= 25%`、阈值、硬门禁求值）；
  3. 消费 **`M2` `ParsedResumeEnvelope`**（核对 `evidence_quote` 原文引号与 `tampering_signals[]`，严禁读 `identity_vault`）；
  4. 消费 **`M3` `ForensicLedgerEnvelope`**（必查五项、自由洞察、知识库裁定、原创/开源 Diff、AgentOPS 体检与 Docker 盲盒体验评分）。
- **向下游输出的交接契约**：
  - 将 `ScoringRouteEnvelope` 写入 `M0 EnvelopeDepot` 并发布 **`scoring.routed`** 事件，交接给 **`M5`**（过线/灰区队列）、**`M8`**（初筛六维基线分供水分挤压比对）与 **`M10`**（观察分布与偏差复盘）。

---

## 2. 核心架构机制设计

### M4-DES-01：行为锚定取证、“无原文真引证自动降档”与客观实测证据硬锚定
- 对简历声称类维度（`dim_system_design`、`dim_llm_forensics`、`dim_growth_signal` 及无仓时的 `dim_agent_ops`），高档评估（`raw_level >= 2`）必须在 `M2 blind_eval_view.redacted_text` 逐字核验 `evidence_quote`；未命中一律压回 `effective_level = 1, downgraded = True`。
- 对仓库与实测维度（`dim_repo_originality`、`dim_agent_ops`、`dim_product_ux`），由 `M3` 客观审计结果硬锚定：套壳 `OSS_COSMETIC_FORK` 原创维封顶 `<= 1` 档；检出明文密钥时 `dim_agent_ops` 压为 `0` 档；容器未实际运行时 `dim_product_ux` 标 `is_missing=True`（杜绝简历自吹文字冒充盲盒体验分）；叠加 Git 突击搬运与背景错位置信度修正。

### M4-DES-02：六维融合评分模型与三大防单点失衡数学护栏
1. **默认六大评估维度（总和 `100%`）**：
   - `D1_CORE_CAPABILITY` 岗位核心能力：**`25%`**
   - `D2_AUTHENTICITY_LOGIC` 经历真实性与逻辑自洽：**`20%`**
   - `D3_KB_ORIGINALITY_BENCH` 知识库原创性与标杆含金量：**`15%`**
   - `D4_REPO_AGENTOPS` 个人代码原创与轻量化 AgentOPS 健康度：**`15%`**
   - `D5_BLIND_PRODUCT_UX` Docker 黑盒真实产品与用户体验：**`15%`**
   - `D6_POTENTIAL_INSIGHT` 工程潜力与 AI 自由洞察：**`10%`**
2. **三道防单点失衡数学护栏（写死在计算内核）**：
   - **护栏 ① 单维有效权重硬封顶 (`<= 25%`)**：计算前校验并在重归一化时执行 Iterative Cap 截断迭代，保证任何单一维度对总分的有效贡献**绝对不超过 `25%`**（若缺失项较多使剩余维度不足 4 维，则剩余均摊封顶并醒目降低覆盖度）；
   - **护栏 ② 单信号扣分封顶 + 同类递减衰减 + 原创提权封顶**：单一负向信号（如某项指标存疑）扣分封顶 **`<= 8` 分**；同类重复问题按 **`1.0x → 0.5x → 0.25x`** 指数递减衰减，杜绝“一处毛病反复扣到 0 分”；个人真实 Toy 项目原创提权封顶 **`<= +10` 分**；
   - **护栏 ③ 缺失维度平滑重归一化**：候选人无公开 GitHub 仓库（`NO_PUBLIC_REPO`）或仓库因外部原因未跑完 Docker 时，**`D4`/`D5` 标为 `N/A (is_missing=True)` 绝不计 0 分**，其余已观察维度按比例平滑重归一化并显式输出 **`coverage_ratio`（如 `4/6 维度`）**，待后续 `M6` 笔试与 `M7` 面试补齐实操证据。

### M4-DES-03：硬门禁端口联动、五态防误杀路由与交接
- ① 上游 `QUARANTINE_RETRY` 或 `M3 analysis_mode == "QUARANTINE_RETRY"` / 网关故障 → **`QUARANTINE_RETRY`**（暂停待重试，绝不误判低分）；
- ② `depot.evaluate_hard_gates` 命中确定性硬伤 → **`HARD_REJECTED`**；
- ③ 均衡总分未达线 → **`ARCHIVED_LOW_FIT`**；
- ④ 能力达线但真实性偏低（或覆盖度不足且存在显著高危疑点）→ **`PAUSED_GRAY_REVIEW`**（交接 `M5` 灰区人工复核）；
- ⑤ 均衡过线且真实性达标 → **`EXAM_ELIGIBLE`**（交接 `M5` 发笔试邀请）。

### M4-DES-04：多维可视化（取代单一二维四象限）
- 将旧版狭隘的二维四象限图升级为三组件联动的立体看板：**六维能力与真实性雷达图** + **可自由切换横纵轴的多维分布气泡图**（气泡大小代表覆盖度，颜色代表分流状态）+ **单项权重实际贡献校验条**（实时证明没有任一维度突破 25% 贡献红线）。

```mermaid
flowchart TD
    Up["M0 交接仓三路输入:\nM1 六维标尺+硬门禁 | M2 盲评原文 | M3 深度查假+AgentOPS+盲测UX"] --> Guard{"上游隔离 / LLM 故障?"}
    Guard -->|"是"| Q["QUARANTINE_RETRY · 暂停待重试"]
    Guard -->|"否"| HG{"硬门禁命中?"}
    HG -->|"是"| HR["HARD_REJECTED · 终态归档"]
    HG -->|"否"| Math["原文引证降档 + 六维融合\n(单项<=25% · 扣分封顶递减 · 缺项重归一化)"]
    Math --> Route["五态防误杀路由\nEXAM_ELIGIBLE | PAUSED_GRAY_REVIEW | ARCHIVED_LOW_FIT"]
    Route -->|"emit(scoring.routed)"| Down["交接 M5 审批发函 · M8 终审基线 · M10 偏差观察"]
```
