# M6 功能与演示文档：35 分钟三段式笔试台、诱饵沙箱与面试回流交接沙盘

## 0. 三档双向对齐追溯表

| 主干能力项 | 设计档 (`design.md`) | 本功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| `M5` 令牌握手校验、一人一卷同构变异与多文件/日志页签工作台 | `M6-DES-01` | `M6-FN-01` / `M6-DEMO-01` | `M6-IMPL-01` / `M6-TC-01` |
| 在线运行公开测试与净空沙箱四级诱饵评分/超时安全反馈 | `M6-DES-02` | `M6-FN-02` / `M6-DEMO-02` | `M6-IMPL-02` / `M6-TC-02` |
| 模块 B（承接 `M3` 疑点）生产容错方案作答与 `LockedCommitment` 透视 | `M6-DES-03` | `M6-FN-03` / `M6-DEMO-03` | `M6-IMPL-03` / `M6-TC-03` |
| 交卷原生 `<dialog>` 90 秒本人 Diff 追问与 `exam.graded` 回流 `M5/M7` 展示 | `M6-DES-04` | `M6-FN-04` / `M6-DEMO-03` | `M6-IMPL-04` / `M6-TC-04` |

---

## 1. 可见工作流程与上下游交接透视界面

1. **候选人真实答题工作台（`/exam/:token`，零红方术语泄漏，`M6-FN-01..04`）**：
   - 若所持令牌尚未在 `M5` 批准发送（`PENDING_APPROVAL`），页面明确展示 `409 该笔试邀请尚未激活` 拦截页；握手通过后加载顶栏 35 分钟服务端倒计时、左栏多文件/故障日志页签编辑器（`models.py` / `state_store.py` / `router.py` / `incident_trace.log`）与右栏模块 B 容错方案作答区。
   - 点击「提交答卷」瞬间，锁定代码并调用原生 `<dialog>.showModal()`（`closedby="none"` 防 `Esc` 逃逸）弹出 **90 秒本人 Diff 行级确认追问**，倒计时归零自动收卷。
2. **负责人四段式交接验收沙盘（`/studio/m6`）**：
   - 上栏展示接过的 **`M5 InvitationTokenEnvelope(SENT)`、`M1 题包配置` 与 `M3 简历待验疑点`**；
   - 中栏步进回放净空沙箱四级得分拆解、抽出的 `LockedCommitment` 参数与 90 秒追问题；
   - 右栏展示写入 `M0 EnvelopeDepot` 的 `ExamAssessmentEnvelope` 以及 **`exam.graded` 双路下游交接回执**（过线时直接显示「已自动回流 `M5` 入列面试待发函，并已锁定供词移交 `M7` 面试官」及跳转 `M5` 按钮）。

---

## 2. 本模块四段式交接演示剧本（Module Demo Playbook）

在 `/studio/m6` 内置 3 组真实调用隔离临时子进程沙箱并写入临时 `EnvelopeDepot + HandoffBus` 的回放剧本：
- **`M6-DEMO-01`（`M5` 激活令牌握手 vs 未批复 `409` 拦截 + 一人一卷同构变异对比演示）**：
  - 先验证未批复令牌开考被 `409` 拦截；再对已激活令牌并排生成甲、乙两套试卷，直观展示游标字段名、超时常量与日志回执码完全异构同构。
- **`M6-DEMO-02`（无脑 AI 粘贴者踩中“表面报错诱饵”在净空沙箱现形演示）**：
  - 真实送入“仅修 `router.py` 表面 `KeyError`”补丁：第 1 步公开冒烟 `2/2` 全绿（诱饵生效）；第 2 步交卷隐藏真根因与日志空批暗桩全红（模块 A 仅 20 分，未达及格线不触发面试函回流）。
- **`M6-DEMO-03`（真工程师全修过线自动回流 `M5` 发面试函 + 锁定供词移交 `M7` vs 替考 `90s` 盲测穿帮对比演示）**：
  - 对比两份高分代码提交：① 真工程师秒答本人 Diff 因果，顺利过线发出 `exam.graded(passed=True)` 回流 `M5` 生成面试待发函，并将 `timeout=300ms` 封入 `locked_commitments[]` 交接 `M7`；② 替考大块粘贴（`max_paste_chars=850, smoke_runs=0`）在 90s 追问胡答，触发 `SUSPECTED_AI_PROXY_EXAM` 风险标移交下游重点核查。
