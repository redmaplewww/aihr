# M4 设计文档：原文引证正交双轴评分器与五态防误杀交接路由器

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| `0..3` 级行为锚定评价与“无原文真引证自动降级”护栏 | `M4-DES-01` | `M4-FN-01` / `M4-DEMO-01` | `M4-IMPL-01` / `M4-TC-01` |
| `CapabilityScore × AuthenticityConfidence` 正交双轴确定性合成 | `M4-DES-02` | `M4-FN-02` / `M4-DEMO-02` | `M4-IMPL-02` / `M4-TC-02` |
| 硬门禁端口联动、五态防误杀路由与向 `M5/M8` 自动交接 | `M4-DES-03` | `M4-FN-03` / `M4-DEMO-03` | `M4-IMPL-03` / `M4-TC-03` |

---

## 1. 模块定位与上下游交接耦合契约

- **核心职责**：初筛阶段的证据汇合裁判所与流量分流器。将上游三路客观输入合成为透明可审计的双轴账单与五态分流决策 `ScoringRouteEnvelope`。
- **强依赖上游交接输入与事件订阅（三路上游汇合耦合）**：
  1. **订阅 `M0 HandoffBus` 的 `forensics.completed` 事件**（由 `M3` 取证完成后发出，自动触发本模块接单算分）；
  2. **消费 `M1` `BlueprintSnapshot` + `HardGateEvaluatorPort`**：经 `M0 EnvelopeDepot` 读取五维 `rubric_dimensions`、双轴阈值 `thresholds{pass_cap, gray_auth}`，并调用 `depot.evaluate_hard_gates(...)` 统一核查确定性硬淘汰规则；
  3. **消费 `M2` `ParsedResumeEnvelope`**：读取 `parse_status`、`tampering_signals[]`（传入硬门禁端口核查 `GATE_PROMPT_INJECTION`）与 `blind_eval_view.redacted_text`（用于**运行时强校验评估器给出的 `evidence_quote` 原文引号是否真实存在**，严禁读 `identity_vault`）；
  4. **消费 `M3` `ForensicLedgerEnvelope`**：读取五探针伤疤与异常信号合成真实性置信度加减流水账。
- **向下游输出的交接契约与耦合波及面**：
  - 将 `ScoringRouteEnvelope` 写入 `M0 EnvelopeDepot` 并发布 **`scoring.routed`** 事件：
    1. **自动触发 `M5`（外发安全闸门与灰区拍板台）**：当 `route_decision == "EXAM_ELIGIBLE"` 时交接 `M5` 生成笔试待发函；当 `route_decision == "PAUSED_GRAY_REVIEW"` 时交接 `M5` 进入灰区人工复核队列停驻等待拍板；
    2. **交接给 `M8`（法庭级终审卷宗）**：`capability_score` 作为终审计算“挤水分前后差值（`water_squeezed_delta = claimed - verified`）”的 `claimed_capability_score` 初筛表观能力基线，同时各分流状态汇总入 `M8` 全局闭合转化漏斗。
- **明确不做什么（Non-Goals）**：不重跑 PDF 解析或代码仓 AST 扫描，不自行签发考核链接或触碰实名邮箱。

---

## 2. 核心架构机制设计

### M4-DES-01：行为锚定取证与“无原文真引证自动降级”铁律
- 双模式维度评估（配置 `AIHR_LLM_API_KEY` 时调 `M0` `OpenAICompatibleGateway`，未配置时走确定性锚定评估器，显式记录 `analysis_mode`）。
- 运行时强制在 `M2` `blind_eval_view.redacted_text` 中核对 `evidence_quote`：凡 `raw_level >= 2` 但引号为空或未在原文命中，一律压回 `effective_level = 1, downgraded = True`。

### M4-DES-02：正交双轴确定性算分与闭合置信度流水账
- `CapabilityScore (0..100)` 按有效档位与蓝图权重计算；`AuthenticityConfidence (0..100%)` 由基准值与来自 `M3` 取证信号的逐笔 `ConfidenceAdjustment(code, delta, reason)` 明细严格相加闭合。

### M4-DES-03：五态防误杀路由与下游交接门控
- ① `M2` 为 `QUARANTINE_RETRY` 或网关抛 `LLMTransientError` → `QUARANTINE_RETRY`（停驻待重评，绝不误判低分）；
- ② `depot.evaluate_hard_gates` 返回非空命中 → `HARD_REJECTED`（终态归档）；
- ③ `CapabilityScore < pass_cap` → `ARCHIVED_LOW_FIT`（终态归档）；
- ④ `CapabilityScore >= pass_cap` 且 `AuthenticityConfidence < gray_auth` → `PAUSED_GRAY_REVIEW`（发射 `scoring.routed` 交接 `M5` 灰区待拍板）；
- ⑤ 双轴过线 → `EXAM_ELIGIBLE`（发射 `scoring.routed` 交接 `M5` 笔试发函闸门）。

```mermaid
flowchart TD
    Up["M0 交接仓三路输入:\nM1 蓝图+硬门禁端口 | M2 盲评原文+篡改信号 | M3 取证账本"] --> Guard{"上游隔离或 LLM 5xx?"}
    Guard -->|"是"| Q["QUARANTINE_RETRY\n写入交接仓 · 停驻待重评"]
    Guard -->|"否"| HG{"M1 硬门禁端口命中?"}
    HG -->|"是"| HR["HARD_REJECTED · 终态归档"]
    HG -->|"否"| Calc["M2 原文引号强校验降档\n+ 双轴正交算分"]
    Calc -->|"能力未达线"| Low["ARCHIVED_LOW_FIT · 终态归档"]
    Calc -->|"高能力 + 低真实性"| Gray["PAUSED_GRAY_REVIEW\nemit(scoring.routed) -> 交接 M5 灰区队列"]
    Calc -->|"双轴过线"| Pass["EXAM_ELIGIBLE\nemit(scoring.routed) -> 交接 M5 笔试发函箱"]
```
