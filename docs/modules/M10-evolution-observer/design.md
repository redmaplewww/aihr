# M10 设计文档：筛查经验观察与自进化引擎

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 全链路静默观察、偏差捕获与 `M3` 自由洞察线索采集 | `M10-DES-01` | `M10-FN-01` / `M10-DEMO-01` | `M10-IMPL-01` / `M10-TC-01` |
| LLM 批量归纳与结构化新审查规则提案合成 | `M10-DES-02` | `M10-FN-02` / `M10-DEMO-01` | `M10-IMPL-02` / `M10-TC-02` |
| 基于 `M9` 历史与优质标杆库的影子回放防误杀校验 | `M10-DES-03` | `M10-FN-03` / `M10-DEMO-02` | `M10-IMPL-03` / `M10-TC-03` |
| 人工审批上线、版本化热注入（`EvolutionRulePort`）与一键回滚 | `M10-DES-04` | `M10-FN-04` / `M10-DEMO-03` | `M10-IMPL-04` / `M10-TC-04` |

---

## 1. 模块定位与上下游交接耦合契约

- **核心职责**：全系统的**自我复盘与持续进化中枢**。专门观察“大量筛查之后发现了什么新规律、哪里判漏了、哪里判严了、HR 人工复核推翻了什么”，让系统随着简历量积累越筛越准，同时严守**“必须经过标杆库影子回测 + 人工批准”**两道防失控铁闸。
- **强依赖上游交接输入与事件订阅**：
  1. 订阅 **`M3` `forensics.completed`**：自动采集 `M3` LLM 自由洞察区上报的 `observation_candidates[]`（新异常手法或隐性优质特征）；
  2. 订阅 **`M4` `scoring.routed`、`M6` `exam.graded`、`M7` `interview.completed`、`M8` `dossier.synthesized`**：自动捕捉**初筛分与笔试/面试实测显著背离**的偏差样本（漏网之鱼或初筛过严）；
  3. 监听 **`M5` `invitation.updated`** 与 HR 人工复核纠偏记录；
  4. 调用 **`M0` `KnowledgeBasePort`** 从 `M9` 拉取历史样本与 **`GOLD_BENCHMARK_RESUME` 优质标杆库** 用于影子回测。
- **向下游输出的交接契约与只读端口**：
  - 向 `M0 EnvelopeDepot` 注册只读端口 **`EvolutionRulePort`**（`depot.get_active_evolution_rules(job_slug, target_stage)`），并在人工批准上线或回滚时发布 **`EvolutionRuleEnvelope`** 与 **`evolution.rule_published`** 事件：
    1. **`M3`（核心查假引擎）**：每次执行全量 LLM 审查前读取 `M3_REVIEW_APPENDIX` 类已激活规则，动态拼入审查补充经验清单；
    2. **`M4` / `M7`**：按需读取 `M4_WEIGHT_HINT` 与 `M7_PROBE_FOCUS` 重点提示；
    3. **`M9`（知识库）**：同步归档已批准经验规则供团队检索追溯。
- **明确不做什么（Non-Goals）**：**绝不允许未经影子回测和人工批准就静默自动修改 `M1` 硬淘汰规则或 `M3` 主提示词**；发现的新规则只能作为“可回滚的增量审查附录”受控生效。

---

## 2. 核心架构机制设计

### M10-DES-01：三类高价值经验源静默采集
- ① **`M3_FREE_INSIGHT`**：`M3` LLM 在必查五项之外自由发现的新包装手法或小众强工程信号；
- ② **`STAGE_DIVERGENCE`**：初筛综合分高但笔试/面试实测拉胯（疑似漏网），或初筛灰区但实测惊艳（疑似过严）；
- ③ **`HUMAN_OVERRIDE`**：HR 在 `M5` 推翻系统推荐或给出明确纠偏备注的样本。

### M10-DES-02：LLM 批量归纳合成规则提案（`EvolutionRuleProposal`）
- 当同类观察积累达到触发批次（可配置，支持手动一键复盘）时，调用 LLM 综合多条证据样本归纳生成结构化草案：标题、适用岗位、目标阶段、具体判断逻辑、正例/反例引用与误伤风险自评（严禁把单份孤立案例直接升格为通用规则）。

### M10-DES-03：基于 `M9` 优质标杆库的影子回放防误杀校验
- 任何提案进入待审批前，自动调用 `M0 depot.query_knowledge(...)` 拉取 `M9` 中的历史简历样本与全部 **`GOLD_BENCHMARK_RESUME` 优质标杆简历**，交由 LLM 以“启用该新规则”视角试跑回测，产出：
  - `caught_risk_count`（额外识别出的风险/水分样本数）
  - `gold_false_positive_rate`（对优质标杆简历的误伤率 — **一旦 > 0，立即亮红牌阻断一键推荐，强制醒目警示**）
  - `sample_size` 与具体受影响案例对比摘要。

### M10-DES-04：人工审批上线、版本化热注入与一键回滚
- 仅管理员在 `/studio/m10` 点击「批准上线」后，规则写入 `m10_active_rules`（版本号单调递增）、封存 `EvolutionRuleEnvelope` 并发布 `evolution.rule_published`。
- 支持随时点击「禁用」或「回滚至上一版本」，立即更新 `EvolutionRulePort` 返回集合并留存完整审计记录。

```mermaid
flowchart LR
    Obs["M3 自由洞察 + M4/M6/M7/M8 偏差\n+ M5 人工纠偏"] --> Store["M10 观察池\n(m10_observations)"]
    Store -->|"批次达到 / 手动触发\nLLM 归纳"| Prop["新规则提案草案\n(m10_rule_proposals)"]
    KB["M9 历史样本 + 优质标杆库"] -->|"KnowledgeBasePort"| Shadow["影子回放防误杀校验\n(标杆误伤率 > 0 红牌警示)"]
    Prop --> Shadow
    Shadow -->|"管理员人工审批"| Active["生效经验库 & EvolutionRulePort\n(支持热注入与一键回滚)"]
    Active -->|"emit(evolution.rule_published)"| Down["动态注入 M3 LLM 审查\n并归档入 M9 知识库"]
```
