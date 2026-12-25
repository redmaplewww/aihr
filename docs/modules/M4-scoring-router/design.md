# M4 设计文档：正交双轴确定性评分与四路分流决策器

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| `0..3` 级行为锚定评价与“无原文引证自动降级”护栏 | `M4-DES-01` | `M4-FN-01` / `M4-DEMO-01` | `M4-IMPL-01` / `M4-TC-01` |
| `CapabilityScore × AuthenticityConfidence` 正交双轴确定性合成 | `M4-DES-02` | `M4-FN-02` / `M4-DEMO-02` | `M4-IMPL-02` / `M4-TC-02` |
| 硬门禁优先、灰区防误杀与网关故障隔离的四路+隔离分流 | `M4-DES-03` | `M4-FN-03` / `M4-DEMO-03` | `M4-IMPL-03` / `M4-TC-03` |

---

## 1. 模块定位与严格边界

- **职责**：纯评估与分流决策模块。消费 `M1`（`BlueprintSnapshot` 与硬门禁规则）、`M2`（`ParsedResumeEnvelope`）与 `M3`（`ForensicLedgerEnvelope`），输出不可变的 `ScoringRouteEnvelope`。
- **明确不做什么（Non-Goals）**：
  - 不自行重跑文件解析或 Git 仓库扫描；
  - 不签发笔试链接或发送邮件（发函与人工审批归属 `M5`）。

---

## 2. 核心架构机制设计

### M4-DES-01：行为锚定取证与“无引证自动降级”铁律
- 支持双模式维度评估器（有 `AIHR_LLM_API_KEY` 时调用 `M0` 的 `OpenAICompatibleGateway`，无密钥时走确定性锚定规则评估器，显式标注 `analysis_mode="llm" | "deterministic"`）。
- **大模型无权写总分，且高档位必验原文引号**：评估器仅对各维度输出 `0..3` 级与 `evidence_quote`；Python 运行时强制校验：凡 `raw_level >= 2` 但 `evidence_quote` 为空或未在 `BlindEvalView.redacted_text` 中命中的，强制降级为 `effective_level = 1` 并标记 `downgraded=True`，根治大模型幻觉给高分。

### M4-DES-02：正交双轴确定性算分（拒绝单一总分掩盖造假风险）
- **能力轴 `CapabilityScore (0..100)`**：`round(sum((effective_level / 3.0) * weight) / sum(weight) * 100, 1)`。
- **真实性置信度轴 `AuthenticityConfidence (0..100%)`**：基于 `M3` 客观台账确定性加减账本（每笔加减均记录 `ConfidenceAdjustment(code, delta, reason)` 明细，如带基线硬指标/多锚点伤疤/已验证迭代仓库加分；无基线悬浮比例/时空穿越/单次空壳假仓库/高黑话密度扣分），绝对透明可审计。

### M4-DES-03：错误隔离与防误杀分流矩阵
1. 若 `M2` 信封为 `QUARANTINE_RETRY`，或 `M4` 调用外部大模型遭遇 `LLMTransientError`（429/5xx/超时） → 直接输出 `route_decision="QUARANTINE_RETRY"`（**绝不塌缩为低分淘汰**）。
2. 若命中 `M1` 确定性硬门禁（如 `M2` 传入的白字注入 `TamperingSignal` 触发 `GATE_PROMPT_INJECTION`） → `HARD_REJECTED`。
3. 若 `CapabilityScore < pass_cap` → `ARCHIVED_LOW_FIT`。
4. 若 `CapabilityScore >= pass_cap` 但 `AuthenticityConfidence < gray_auth` → **`PAUSED_GRAY_REVIEW`（高能力但重度包装嫌疑，进灰区人工复核，不静默误杀也不盲目自动发卷）**。
5. 双轴同时达标 → `EXAM_ELIGIBLE`。

```mermaid
flowchart TD
    In["M1 蓝图 + M2 解析信封 + M3 取证信封"] --> Err{"解析隔离或 LLM 5xx?"}
    Err -->|"是"| Q["QUARANTINE_RETRY (故障隔离)"]
    Err -->|"否"| HG{"命中确定性硬门禁?"}
    HG -->|"是"| HR["HARD_REJECTED (硬淘汰)"]
    HG -->|"否"| Math["有引证降级校验 + 双轴确定性算分"]
    Math --> R{"双轴四象限判定"}
    R -->|"能力未达线"| Low["ARCHIVED_LOW_FIT"]
    R -->|"高能力 + 低真实性"| Gray["PAUSED_GRAY_REVIEW (灰区待拍板)"]
    R -->|"高能力 + 达标真实性"| Pass["EXAM_ELIGIBLE (准入笔试)"]
```
