# M5 设计文档：灰区人工复核队列与邮件外发安全闸门

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| `PAUSED_GRAY_REVIEW` 灰区一等等待状态与人工拍板闭环 | `M5-DES-01` | `M5-FN-01` / `M5-DEMO-01` | `M5-IMPL-01` / `M5-TC-01` |
| `APPROVAL_GATE` / `FULL_AUTO` 双阶段发函闸门（笔试函 + 面试函） | `M5-DES-02` | `M5-FN-02` / `M5-DEMO-02` | `M5-IMPL-02` / `M5-TC-02` |
| 回邮二次核验拦截、HMAC 用途绑定令牌与可插拔投递传输 | `M5-DES-03` | `M5-FN-03` / `M5-DEMO-03` | `M5-IMPL-03` / `M5-TC-03` |

---

## 1. 模块定位与严格边界

- **职责**：集中管理所有“跨阶段人类审批闸门与对外候选人触达信箱”。承接 `M4` 的初筛分流结论（处理灰区复核与笔试发函）以及 `M6` 的笔试过线结论（处理面试发函），签发受保护的 `InvitationTokenEnvelope`。
- **明确不做什么（Non-Goals）**：
  - 不修改 `M4` 的初筛得分或 `M6` 的笔试得分；
  - 在 `APPROVAL_GATE` 待批复状态解除前，签发的会话准入状态保持 `PENDING_APPROVAL`，下游 `M6/M7` 据此拒绝未审批提前抢跑开考/开面。

---

## 2. 核心架构机制设计

### M5-DES-01：等待人工是一等持久化状态
- 凡 `M4` 判定为 `PAUSED_GRAY_REVIEW` 的高能力低真实性候选人，停留在灰区队列并附上 `M3/M4` 疑点摘要；只有显式的人工拍板动作（`approve_exam` 或 `reject`）才能推进状态，任何定时任务或自动重扫均不得越权放行。

### M5-DES-02：统一管理 `EXAM` 与 `INTERVIEW` 两类外发安全闸门
- 读取岗位 `BlueprintSnapshot.outbound_mode`：
  - `APPROVAL_GATE`（默认）：生成待发信件置于 `outbox_status="PENDING_APPROVAL"`，经人工点击批准后才调用 `OutboundTransport.send()` 转为 `SENT`；
  - `FULL_AUTO`：校验通过后直接投递置为 `SENT`。

### M5-DES-03：防退信硬阻断与可插拔传输器
- 投递前强制二次核查 `M2` `ParsedResumeEnvelope.identity_vault.email_verified`：若为 `False`，强制置为 `BLOCKED_INVALID_EMAIL` 并禁止调用任何发信传输器。
- 调用 `M0` `sign_purpose_token` 生成用途隔离的 `/exam/<exam_token>` 或 `/interview/<interview_token>`；默认使用本地文件留档传输器 `LocalOutboxTransport`（零外部邮箱配置即可直接在网页提取专属链接实测），同时提供标准可插拔 `SmtpOutboundTransport`。

```mermaid
stateDiagram-v2
    [*] --> GRAY_WAITING: M4 判定 PAUSED_GRAY_REVIEW
    GRAY_WAITING --> REJECTED_BY_HUMAN: 人工拍板淘汰
    GRAY_WAITING --> OUTBOX_CHECK: 人工批准发笔试函
    [*] --> OUTBOX_CHECK: M4 判定 EXAM_ELIGIBLE 或 M6 笔试通过
    OUTBOX_CHECK --> BLOCKED_INVALID_EMAIL: email_verified == False
    OUTBOX_CHECK --> PENDING_APPROVAL: APPROVAL_GATE 模式
    OUTBOX_CHECK --> SENT: FULL_AUTO 模式
    PENDING_APPROVAL --> SENT: HR 一键批准投递 (激活下游开考/开面权限)
```
