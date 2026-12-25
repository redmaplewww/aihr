# M8 设计文档：候选人三关对比终审报告与招聘漏斗

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 全链路 `M1..M7` 只读信封自动汇聚、水分挤压量化与五档终审定性 | `M8-DES-01` | `M8-FN-01` / `M8-DEMO-01` | `M8-IMPL-01` / `M8-TC-01` |
| 跨三关【简历 × 笔试/代码 × 面试】主张对质矩阵、三大切片与终面弹药 | `M8-DES-02` | `M8-FN-02` / `M8-DEMO-02` | `M8-IMPL-02` / `M8-TC-02` |
| 全局 `M2..M8` 闭合招聘转化漏斗与阶段性档案优雅兼容聚合 | `M8-DES-03` | `M8-FN-03` / `M8-DEMO-03` | `M8-IMPL-03` / `M8-TC-03` |

---

## 1. 模块定位与全链路七路交接收口契约

- **核心职责**：全系统所有上游模块交接产物的**终审汇报合龙层**。自动订阅考核完赛事件，从 `M0 EnvelopeDepot` 纯只读拉齐 `M1..M7` 七路不可变信封，把跨三关挤压水分的全过程浓缩为一屏可拍板的《候选人三维验真终审卷宗》（`ExecutiveDossierEnvelope`）与全局闭合转化漏斗。
- **强依赖全链路上游交接输入与双事件订阅（7-Way Upstream Coupling）**：
  - **订阅 `M0 HandoffBus` 的 `exam.graded` 与 `interview.completed` 事件**（笔试完赛即自动生成/刷新阶段性卷宗，面试完赛即自动合成终审完整卷宗）：
    1. **`M1` `BlueprintSnapshot`**：获取岗位标题、各维度权重基准与终审及格标尺；
    2. **`M2` `ParsedResumeEnvelope`**：受控解封 `IdentityVault` 候选人姓名/回邮用于终审展示，并统计入库与 `QUARANTINE_RETRY` 乱码隔离人数；
    3. **`M3` `ForensicLedgerEnvelope`**：提取【简历原文主张】、【LLM 必查五项与自由洞察】、【原创/开源库 `git diff` 净改动结论】、【轻量化 AgentOPS 评级】及【Docker 盲盒真实用户产品动线/UX 评分与 Bug】；
    4. **`M4` `ScoringRouteEnvelope`**：提取初筛六维均衡分 `claimed_balanced_score`、证据覆盖度与初筛五态分流分布；
    5. **`M5` `InvitationTokenEnvelope`**：聚合待批复、已发送与无效邮箱阻断触达状态；
    6. **`M6` `ExamAssessmentEnvelope`**：提取 18 分钟轻量笔试代码修复与短设计得分、`design_notes[]` 及温和基础防作弊参考注记（已取消 90s Diff 追问）；
    7. **`M7` `InterviewAssessmentEnvelope`**：提取经七层四维立体深挖、四源对质后的 `verified_capability_score`、`verified_authenticity_confidence` 及防作弊切屏分级（`CLEAN | WARN | CRITICAL`）。
- **向下游交付契约**：将 `ExecutiveDossierEnvelope` 写入 `M0 EnvelopeDepot`（发布 `dossier.synthesized`）供老板/用人主管拍板，并同步通知 **`M9`（支持 HR 一键标星沉淀为优质标杆简历）** 与 **`M10`（闭环偏差复盘）**，保持对 `M1..M7` 100% 纯只读。

---

## 2. 核心架构机制设计

### M8-DES-01：水分挤压量化、AI 协同画像与五档终审定性
- 计算 **`water_squeezed_delta = round(claimed_capability_score - verified_capability_score, 1)`**（精准量化笔试与面试挤掉了多少简历包装水分！）。
- 划分三类 AI 协同画像（`GENUINE_AI_DRIVER` / `PACKAGED_TEMPLATE_JUNIOR` / `HIGH_RISK_FAB_OR_COPILOT`）与五档定性（`STRONG_RECOMMEND`、`RECOMMEND_DOWNGRADED`、`GRAY_HUMAN_REVIEW`、`REJECT_FABRICATION`、`REJECT_CAPABILITY`）。

### M8-DES-02：法庭级三维供词对质三件套
- `claim_reality_matrix[]`：逐行并排对齐 `M3` 简历原话 × `M3/M6` 代码与笔试实测 × `M7` 面试供词 × 最终核证结论（每格绑定源信封锚点可溯源）；
- `decisive_moments[]`：按判别权重自动提炼 Top-3 决定性交锋切片；
- `final_round_ammo[]`：针对剩余边界生成 2～3 条供老板真人终面直击要害的具体追问问题。

### M8-DES-03：全局 `M2..M8` 闭合转化漏斗与半程档案优雅降级
- 直接扫描 `M0 EnvelopeDepot` 中各阶段信封真实状态生成全链路闭合计数漏斗；对中途止步于初筛或笔试的候选人诚实生成阶段性快照并标注未考环节，绝不崩溃或捏造分数。

```mermaid
flowchart TD
    Bus["M0 HandoffBus 事件触发:\nexam.graded / interview.completed"] --> Agg["M8 DossierSynthesizer\n从 M0 EnvelopeDepot 纯只读拉齐 M1..M7 全套信封"]
    Agg --> Dossier["ExecutiveDossierEnvelope\n(五档定性 + 水分挤压差值 + 三维对质表 + 三大切片 + 终面弹药)"]
    Agg --> Funnel["全局 M2->M8 闭合转化漏斗与核验真分排行榜"]
```
