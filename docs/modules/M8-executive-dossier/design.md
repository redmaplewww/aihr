# M8 设计文档：法庭级三维验真终审卷宗与全局漏斗决策看板

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 跨阶段只读信封汇聚与五档定性/三维水分挤压裁决算法 | `M8-DES-01` | `M8-FN-01` / `M8-DEMO-01` | `M8-IMPL-01` / `M8-TC-01` |
| 核心主张 vs 实测供词对质矩阵、三大决定性切片与终面弹药 | `M8-DES-02` | `M8-FN-02` / `M8-DEMO-02` | `M8-IMPL-02` / `M8-TC-02` |
| 全局招聘转化漏斗与终审榜单聚合（优雅兼容部分阶段档案） | `M8-DES-03` | `M8-FN-03` / `M8-DEMO-03` | `M8-IMPL-03` / `M8-TC-03` |

---

## 1. 模块定位与严格边界

- **职责**：全链路的最终汇报收口层。纯只读汇聚 `M1..M7` 各模块已落盘的标准信封快照，合成一页即可拍板的《候选人三维验真终审卷宗》（`ExecutiveDossierEnvelope`）与全局转化漏斗看板。
- **明确不做什么（Non-Goals）**：
  - 不反向修改 `M2..M7` 任何上游信封或状态；
  - 若候选人中途止步于初筛或笔试，按实际已产出的信封诚实生成阶段性卷宗快照，绝不捏造未发生阶段的分数。

---

## 2. 核心架构机制设计

### M8-DES-01：三维验真坐标、水分挤压量与五档终审定性
- **水分挤压量化**：对比 `M4` 初筛表观能力分 `claimed_capability_score` 与经 `M6` 笔试沙箱 + `M7` 对抗面试挤压后的真实硬实力 `verified_capability_score`，计算 `water_squeezed_delta = claimed - verified`。
- **AI 协同画像三分类**：`GENUINE_AI_DRIVER`（能驾驭 AI 且吃透每行改动与底层边界） / `PACKAGED_TEMPLATE_JUNIOR`（教程套皮或背题包装型初级） / `HIGH_RISK_FAB_OR_COPILOT`（核心造假、笔试代写穿帮或高频提词器傀儡）。
- **五档终审定性**：`STRONG_RECOMMEND`、`RECOMMEND_DOWNGRADED`（挤干水分后可按真实定级面谈）、`GRAY_HUMAN_REVIEW`、`REJECT_FABRICATION`、`REJECT_CAPABILITY`。

### M8-DES-02：法庭级证据链三件套
1. `claim_reality_matrix`：逐行对齐【简历原话】×【Git/笔试实测证据】×【面试追问供词】×【坐实/挤水/穿帮裁决】，每行保留来源信封引用便于一键溯源。
2. `decisive_moments`：按判别力优先级自动摘取最多 3 段关键交锋切片（如“20 秒答出代码行级追问”“当场驳斥 KV-Cache 诱饵”或“顺杆认领伪概念诱饵”）。
3. `final_round_ammo`：基于剩余未见底边界或锁定的供词，自动生成 2～3 条供老板真人终面 15 分钟直击要害的追问建议。

### M8-DES-03：全局漏斗与榜单只读聚合
- 汇总各模块信封计数，生成从投递入库、解析隔离、静态验真过线、发函批复、笔试通过、面试完成到终审推荐的真实动态漏斗与排行视图。

```mermaid
flowchart TD
    E2["M2 解析信封"] & E3["M3 取证信封"] & E4["M4 双轴信封"] & E6["M6 笔试信封"] & E7["M7 面试信封"] --> Agg["M8 只读信封汇聚器"]
    Agg --> Dossier["ExecutiveDossierEnvelope\n(三维坐标 + 水分挤压 + 对质表 + 三大切片 + 终面弹药)"]
    Agg --> Funnel["全局招聘漏斗与终审排行榜"]
```
