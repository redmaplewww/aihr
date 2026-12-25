# M7 设计文档：三权分立红蓝对抗面试、跨阶段供词对质与反提词器引擎

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| `M5` 面试令牌握手、免摄像头混合工作台与 AST 级三权分立隔离 | `M7-DES-01` | `M7-FN-01` / `M7-DEMO-01` | `M7-IMPL-01` / `M7-TC-01` |
| 承接 `M3` 疑点的五级剥洋葱状态机（禁空话跳题 + 2 轮闪避锁死） | `M7-DES-02` | `M7-FN-02` / `M7-DEMO-01` | `M7-IMPL-02` / `M7-TC-02` |
| 合理谬误诱饵分水岭与 `L5` 承接 `M3/M6` 跨材料供词当面对质 | `M7-DES-03` | `M7-FN-03` / `M7-DEMO-02` | `M7-IMPL-03` / `M7-TC-03` |
| 反提词器动力学 25s 快问打断、漏洞坐实只降不升与 `interview.completed` 交接 | `M7-DES-04` | `M7-FN-04` / `M7-DEMO-03` | `M7-IMPL-04` / `M7-TC-04` |

---

## 1. 模块定位与多路上游合围交接契约

- **核心职责**：全链路跨阶段供词对质的终极审讯场。将候选人在简历与代码仓留下的静态疑点（`M3`）和在笔试刚签字画押的工程参数供词（`M6`）汇集到三权分立控制面，通过免摄像头五级剥洋葱、合理谬误诱饵与 25 秒反提词器快问挤干全部包装水分。
- **强依赖四路上游交接输入与前置握手（Upstream Coupling）**：
  1. **与 `M5` 强制准入握手**：开面第一步必调 `M0` `depot.require_active_invitation(token, "INTERVIEW")` 核验 `outbox_status == "SENT"`（未批复或拿 `EXAM` 令牌混用直接返回 HTTP `409/403`）；
  2. **消费 `M1` `BlueprintSnapshot`**：读取岗位绑定的 `interview_playbook_id`（含领域专属合理谬误诱饵题库）；
  3. **消费 `M3` `ForensicLedgerEnvelope`**：装载 `initial_hypotheses[]` 作为五级漏斗攻坚队列，装载 `FAKE_AGENT_STUB` 的精确源码 `file:line` 作为跨材料代码对质锚点；
  4. **消费 `M6` `ExamAssessmentEnvelope`**：装载 **`locked_commitments[]`**（候选人在笔试模块 B 承诺的超时、锁粒度、吞吐参数）与 `SUSPECTED_AI_PROXY_EXAM` 替考风险标记（命中该标记时首轮即提高追问烈度直击笔试方案细节！）。
- **向下游输出的交接契约与耦合波及面**：
  - 面试收官时将 `InterviewAssessmentEnvelope` 写入 `M0 EnvelopeDepot` 并发布 **`interview.completed`** 事件，**自动级联触发下游 `M8` 汇聚全链路信封合成《候选人三维验真终审卷宗》**。
- **明确不做什么（Non-Goals）**：绝不直接 `import m6` 内部代码（仅通过 `EnvelopeDepot` 读取标准信封）；绝不要求开启摄像头；绝不单凭一次网络延迟直接静默判 0 分踢人。

---

## 2. 核心架构机制设计

### M7-DES-01：`M5` 令牌握手与三权分立物理隔离（绑定 `PRM-001` / `PRM-002`）
- `TacticalPlanner`（纯 Python 确定性控制面）→ `InterviewerActor`（绑定 `PRM-001`，**AST 静态扫描强制校验零数据库与零评分写引用**）→ `IndependentEvaluator`（绑定 `PRM-002`，视回答为不可信证词，越狱标 `INJECTION_BLOCKED` 零提分，漏洞坐实后 `capability_delta <= 0` 单调只降不升）。

### M7-DES-02：五级剥洋葱漏斗（`L1 -> L5`）
- `L1_OWNERSHIP_SLICE` → `L2_SCAR_PARAMS` → `L3_GRAVEYARD_TRADEOFF` → `L4_MUTATE_CONSTRAINT` → `L5_CROSS_ARTIFACT_CONFRONT`；空话黑话敷衍时禁止跳题必须同题升层，连续 2 轮实质闪避锁死 `EVADED` 切下一疑点。

### M7-DES-03：合理谬误诱饵与 `M3/M6` 跨材料供词当面对质
- 顺杆附和违背底层不变量的伪优化诱饵判 `BAIT_SWALLOWED`，当场纠偏判 `BAIT_DEFEATED`；一旦本轮口述与 `M6` `locked_commitments[]`（如笔试写 500ms 同步锁、面试吹 20ms 无锁异步）或 `M3` `FAKE_AGENT_STUB` 正面冲突，下一轮强制切 `L5` 引用上游原词当面对质。

### M7-DES-04：反实时提词器动力学、25 秒快问打断与 `interview.completed` 交接发布
- 检出 `first_token_latency_ms >= 4200ms` 静默后突吐分点长文 `>= 260` 字或切屏粘贴时，记 `teleprompter_flag=True` 并强制将下一轮切入 **`RAPID_FIRE_25S`（限时 25 秒指代/封底心算短问）**；完赛封存信封入 `M0 EnvelopeDepot` 并发射 `interview.completed`。

```mermaid
flowchart LR
    Up["四路交接合围:\nM5 SENT态面试令牌 + M1 剧本\n+ M3 HYP-*/代码行号 + M6 LockedCommitment"] --> Planner["M7 三权分立引擎\nPlanner(L1-L5/25s) -> Actor(零写权) -> Evaluator(只降不升)"]
    Planner -->|"publish(InterviewAssessmentEnvelope)\n+ emit(interview.completed)"| M8["M0 HandoffBus 自动级联触发:\nM8 法庭级三维终审卷宗合成"]
```
