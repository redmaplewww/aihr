# M6 设计文档：反 AI 三段式灰盒笔试、净空子进程沙箱与供词回流交接引擎

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| `M5` 激活令牌前置握手、可插拔题包与一人一卷同构变异 | `M6-DES-01` | `M6-FN-01` / `M6-DEMO-01` | `M6-IMPL-01` / `M6-TC-01` |
| 模块 A 表面报错诱饵 vs 日志暗桩排障 + 白名单净空子进程沙箱 | `M6-DES-02` | `M6-FN-02` / `M6-DEMO-02` | `M6-IMPL-02` / `M6-TC-02` |
| 模块 B 承接 `M3` 简历疑点方案重构与 `LockedCommitment` 供词抽取 | `M6-DES-03` | `M6-FN-03` / `M6-DEMO-03` | `M6-IMPL-03` / `M6-TC-03` |
| 模块 C 交卷同秒 `90s` 本人 Diff 盲测、逾期硬门禁与 `exam.graded` 回流交接 | `M6-DES-04` | `M6-FN-04` / `M6-DEMO-03` | `M6-IMPL-04` / `M6-TC-04` |

---

## 1. 模块定位与上下游交接耦合契约

- **核心职责**：在候选人可使用本地 AI 编程工具的现实环境下，通过 35 分钟三段式实战闭环（灰盒诱饵排障 + 个人简历方案锁定 + 交卷瞬时 90 秒本人 Diff 行级追问）筛出真懂代码的工程师，并完成“笔试过线回流发面试函”与“技术参数供词锁移交面试官”的双路交接。
- **强依赖上游交接输入与前置握手（Upstream Coupling）**：
  1. **与 `M5` 强制准入握手**：开考入口第一步必调 `M0` `depot.require_active_invitation(token, "EXAM")`——仅当 `InvitationTokenEnvelope` 签名为 `EXAM` 且 **`outbox_status == "SENT"`** 时放行（若仍处于 `PENDING_APPROVAL` 未批复，直接抛 `HandoffPreconditionError` -> HTTP `409` 阻断越门禁开考）；
  2. **消费 `M1` `BlueprintSnapshot`**：读取岗位绑定的 `exam_cartridge_id` 与笔试及格线 `thresholds.exam_pass`，逾期扫描时调用 `depot.evaluate_hard_gates` 触发 `GATE_EXAM_EXPIRED`；
  3. **消费 `M3` `ForensicLedgerEnvelope`**：读取该候选人简历中优先级最高的待核验主张与 `initial_hypotheses[]`，动态生成模块 B 专属生产容错重构题（若无高风险疑点则回退蓝图默认重构题）。
- **向下游输出的交接契约与耦合波及面（一处完赛、三路下游强依赖）**：
  - 将 `ExamAssessmentEnvelope` 写入 `M0 EnvelopeDepot` 并发布 **`exam.graded`** 事件（注意：不是直接 `import m5` 发邮件，而是通过 `HandoffBus` 标准事件驱动下游！）：
    1. **回流触发 `M5`（发函安全闸门）**：当 `passed == True` 时，`M5` 订阅处理器自动接单生成该候选人的 `INTERVIEW` 面试邀约待发函（或 `FULL_AUTO` 自动发送）；
    2. **交接给 `M7`（红蓝对抗面试）**：`locked_commitments[]`（候选人在模块 B 亲笔写下的超时阈值、批次大小、同步/异步锁机制等供词承诺）与 `SUSPECTED_AI_PROXY_EXAM` 标记成为 `M7` `L5_CROSS_ARTIFACT_CONFRONT` 跨材料当面对质的呈堂证供；
    3. **交接给 `M8`（法庭级终审卷宗）**：填充三维对质矩阵的【笔试沙箱与行级盲测实证】列，并触发阶段性卷宗快照更新。
- **明确不做什么（Non-Goals）**：绝不信任客户端传入的任何时间戳参数；绝不向候选人端响应泄漏后台隐藏测试断言或红方诱饵词。

---

## 2. 核心架构机制设计

### M6-DES-01：`M5` 激活令牌握手、可插拔题包与一人一卷同构变异
- 基于 `sha256(candidate_id)` 确定性变异微仓库游标字段名、幂等窗口阈值与空批回执码，确保 starter 代码、`incident_trace.log`、公开冒烟用例与后台隐藏断言四者严格同构，客户端 DTO 100% 白名单投影。

### M6-DES-02：表面报错诱饵 + 日志暗桩 + 白名单净空子进程沙箱
- `router.py` 设显眼 `KeyError` 表面诱饵（仅修表面即可让 2 个公开冒烟用例全绿，但模块 A 封顶 `<= 35` 分）；真根因在 `state_store.py` 异常未回滚游标与 `incident_trace.log` 空批次 `batch=[]` 不变量暗桩（四级计分：冒烟 20% + 根因 40% + 暗桩 25% + 改动克制度 15%）。
- `IsolatedPythonSandbox` 在独立临时目录以 `python -I -B` 启动子进程，白名单环境变量彻底剥离 `AIHR_* / OPENAI_* / *KEY* / *SECRET*`，超时强杀整个进程树。

### M6-DES-03：模块 B 承接 `M3` 疑点重构与 `LockedCommitment` 供词抽取
- 交卷时先调 `M0` `detect_prompt_injection_text` 拦截越狱（命中记 0 分标 `PROMPT_INJECTION_ATTEMPT`），再抽取具体数值参数（如 `timeout=300ms`、`batch_size=32`）与并发机制断言写入 `locked_commitments[]`。

### M6-DES-04：交卷瞬时服务端 `90s` 本人 Diff 盲测与 `exam.graded` 回流发布
- 交卷同秒计算 `unified_diff` 点名本人修改的文件、行号与变量生成 2 道追问（服务端 `clock_fn` 锁定 `now + 90s`）；大块单次粘贴（零冒烟自测）且盲测失守标 `SUSPECTED_AI_PROXY_EXAM`（交 `M7` 重点核查）；封存信封入 `M0 EnvelopeDepot` 并发射 `exam.graded`。

```mermaid
flowchart LR
    Up["前置握手与交接:\nM5 SENT态 EXAM令牌 + M1 题包 + M3 简历疑点"] --> Exam["M6 同构变异排障 + 净空子进程沙箱\n+ 模块B抽供词 + 90s 本人 Diff 追问"]
    Exam -->|"publish(ExamAssessmentEnvelope)\n+ emit(exam.graded)"| Depot["M0 EnvelopeDepot & HandoffBus"]
    Depot -->|"passed==True 自动回流"| M5["M5 入列 INTERVIEW 面试待发函"]
    Depot -->|"locked_commitments[] 供词锁"| M7["M7 L5 跨材料当面对质"]
    Depot -->|"笔试实测切片"| M8["M8 法庭级三维终审卷宗"]
```
