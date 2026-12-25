# M5 设计文档：灰区人工复核、双阶段发函安全闸门与准入令牌双向握手枢纽

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| `PAUSED_GRAY_REVIEW` 灰区一等停驻队列与人工拍板闭环 | `M5-DES-01` | `M5-FN-01` / `M5-DEMO-01` | `M5-IMPL-01` / `M5-TC-01` |
| 承接 `M4` 笔试函与 `M6` 回流面试函的 `APPROVAL_GATE / FULL_AUTO` 双模闸门 | `M5-DES-02` | `M5-FN-02` / `M5-DEMO-02` | `M5-IMPL-02` / `M5-TC-02` |
| 联动 `M2` 回邮硬阻断、激活 `SENT` 态令牌写入交接仓与下游 `M6/M7` 准入握手 | `M5-DES-03` | `M5-FN-03` / `M5-DEMO-03` | `M5-IMPL-03` / `M5-TC-03` |

---

## 1. 模块定位与双向交接枢纽契约

- **核心职责**：全链路承上启下的**人类审批与对外触达双向安全枢纽**。统一把守“初筛过线发笔试函”与“笔试过线回流发面试函”两道关口，并通过写入 `M0 EnvelopeDepot` 的 `InvitationTokenEnvelope` 严格控制下游 `M6` 笔试与 `M7` 面试的会话准入权限。
- **强依赖上游交接输入与双路事件订阅（Upstream Coupling）**：
  1. **订阅 `M4` 发布的 `scoring.routed` 事件**：读取 `ScoringRouteEnvelope`——若为 `PAUSED_GRAY_REVIEW` 则转入 `m5_gray_reviews` 灰区队列停驻等待人工拍板；若为 `EXAM_ELIGIBLE` 则进入笔试发函流水线；
  2. **订阅 `M6` 发布的 `exam.graded` 回流事件**（打通笔试到面试的自动衔接！）：读取 `ExamAssessmentEnvelope`——当 `passed == True` 时自动进入 `INTERVIEW` 面试邀约发函流水线；
  3. **消费 `M1` `BlueprintSnapshot.outbound_mode`**（决定走 `APPROVAL_GATE` 待批复还是 `FULL_AUTO` 自动发信）与 **`M2` `ParsedResumeEnvelope.identity_vault`**（受控解封真实收件邮箱并强制核查 `email_verified`）。
- **向下游输出的交接契约与准入握手守卫（Downstream Coupling）**：
  - 每次入列或批准发送，均将最新版本的 `InvitationTokenEnvelope` 写入 `M0 EnvelopeDepot` 并发布 **`invitation.updated`** 事件：
    - 当处于 `PENDING_APPROVAL`（默认 `APPROVAL_GATE` 尚未点击批准）或 `BLOCKED_INVALID_EMAIL` 时，下游 **`M6` 开考（`/api/m6/sessions/{token}/start`）与 `M7` 开面（`/api/m7/sessions/{token}/start`）** 调用 `depot.require_active_invitation(token, purpose)` 必被 `HandoffPreconditionError (HTTP 409)` 铁壁拦截，彻底封死越门禁抢跑！
    - 唯有 HR 点击批准（或 `FULL_AUTO` 校验通过）投递成功后，信封更新为 **`outbox_status="SENT"`**，下游 `M6/M7` 握手即刻解锁放行，且所有发函状态同步供 `M8` 全局转化漏斗聚合。
- **明确不做什么（Non-Goals）**：不篡改 `M4` 初筛分或 `M6` 笔试分，不做群发营销邮件。

---

## 2. 核心架构机制设计

### M5-DES-01：灰区人工拍板是一等持久化停驻态
- `PAUSED_GRAY_REVIEW` 候选人附带 `M3/M4` 核心疑点摘要停驻在 `m5_gray_reviews`；仅显式人工拍板 `approve_exam`（转入笔试发函流水线）或 `reject`（终态归档）可推进状态。

### M5-DES-02：统一承接 `EXAM` 与 `INTERVIEW` 双阶段发函闸门
- 按 `M1` `outbound_mode` 控制：`APPROVAL_GATE`（默认）先写 `PENDING_APPROVAL` 信封入 `EnvelopeDepot`，经人工点击 `approve` 调用 `OutboundTransport.send()` 后升级为 `SENT`；`FULL_AUTO` 在邮箱合法时直接发送并置 `SENT`。

### M5-DES-03：`M2` 回邮二次核验硬阻断、跨用途 HMAC 令牌与本地直达传输
- 若 `M2` `identity_vault.email_verified == False`，强制置 `outbox_status="BLOCKED_INVALID_EMAIL"` 写入交接仓并禁止 `approve` 外发；调用 `M0` `sign_purpose_token` 生成用途隔离的 `EXAM` / `INTERVIEW` 令牌；内置 `LocalOutboxTransport`（免配企业邮箱即可在页面一键跳入已激活的笔试台/面试间）与可插拔 `SmtpOutboundTransport`。

```mermaid
flowchart LR
    M4["M4 scoring.routed\n(EXAM_ELIGIBLE / PAUSED_GRAY_REVIEW)"] --> Gate["M5 灰区拍板 & 发函安全闸门\n(核查 M1 模式 + M2 email_verified)"]
    M6Back["M6 exam.graded\n(passed == True 面试函回流)"] --> Gate
    Gate -->|"PENDING_APPROVAL / BLOCKED"| Lock["M0 EnvelopeDepot\n(M6/M7 握手返回 HTTP 409 阻断)"]
    Gate -->|"HR 批准发送 (或 FULL_AUTO)"| Sent["M0 EnvelopeDepot (outbox_status=SENT)\nemit(invitation.updated) -> 解锁 M6 开考 / M7 开面"]
```
