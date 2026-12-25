# M7 设计文档：三权分立红蓝对抗面试与反实时提词器引擎

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 三权分立物理隔离（`Planner` + 零写权 `Actor` + `Evaluator`） | `M7-DES-01` | `M7-FN-01` / `M7-DEMO-01` | `M7-IMPL-01` / `M7-TC-01` |
| 五级剥洋葱深挖状态机（禁空话跳题 + 连续 2 轮闪避锁死切题） | `M7-DES-02` | `M7-FN-02` / `M7-DEMO-01` | `M7-IMPL-02` / `M7-TC-02` |
| 合理谬误诱饵（`BAIT_PLAUSIBLE_FLAW`）与跨材料铁证对质（`L5`） | `M7-DES-03` | `M7-FN-03` / `M7-DEMO-02` | `M7-IMPL-03` / `M7-TC-03` |
| 免摄像头动力学检测、25s 快问快答打断与漏洞坐实只降不升 | `M7-DES-04` | `M7-FN-04` / `M7-DEMO-03` | `M7-IMPL-04` / `M7-TC-04` |

---

## 1. 模块定位与严格边界

- **职责**：消费 `M1` 蓝图、`M3` 初始疑点台账、`M5` 已激活面试邀请与 `M6` 笔试评估信封（含 `LockedCommitment` 与笔试代写疑点），执行免摄像头多轮红蓝对抗核查，产出不可变的 `InterviewAssessmentEnvelope`。
- **明确不做什么（Non-Goals）**：
  - **绝不反向导入 `M6` 笔试内部代码**（防越狱检测统一调用 `M0` `kernel.security`，笔试供词仅从 `ExamAssessmentEnvelope` 只读读取）；
  - 不要求开启摄像头；不单凭延迟或切屏遥测直接中断面试清零。

---

## 2. 核心架构机制设计

### M7-DES-01：三权分立控制面（根治话术套分与越狱提分）
1. `TacticalPlanner`（确定性控制面）：纯 Python 状态机，规划下一轮 `TacticalDirective`（目标疑点、漏斗层级 `L1..L5`、是否投诱饵、是否切 25 秒快问快答）。
2. `InterviewerActor`（只读发问面）：**源码级物理隔离，严禁导入数据库或持有分数/台账写引用**，仅将 `TacticalDirective` 渲染为自然技术追问。
3. `IndependentEvaluator`（独立裁决面）：核对回答实质度、越狱指令、动力学特征与跨材料冲突，执行**“一旦坐实漏洞（`CONTRADICTED / EVADED / BAIT_SWALLOWED`），能力核验分严格只降不升”**单调性铁律。

### M7-DES-02：五级剥洋葱漏斗（`L1 -> L5`）
- `L1_OWNERSHIP_SLICE`（切个人代码边界）→ `L2_SCAR_PARAMS`（索要坏例与非整参数）→ `L3_GRAVEYARD_TRADEOFF`（拷问弃用方案临界点）→ `L4_MUTATE_CONSTRAINT`（当场砍半预算/放大抖动改白板）→ `L5_CROSS_ARTIFACT_CONFRONT`（跨材料对质）。
- 回答空泛黑话时**禁止跳题**，必须同题升一级追击；同一疑点连续 2 轮实质闪避即锁为 `EVADED` 并切下一题防死循环。

### M7-DES-03：合理谬误诱饵与跨材料供词对质
- **合理谬误诱饵**：中段抛出听似行话但违背底层不变量的伪优化假设（如并发 decode 原地覆写共享只读 KV 块）；顺杆认领判 `BAIT_SWALLOWED` 重扣真实性，当场指出冲突机理判 `BAIT_DEFEATED` 提升真实性。
- **跨材料对质**：口述方案/参数与 `M6` `LockedCommitment`（如笔试锁死 500ms 同步阻塞，面试吹嘘 20ms 全异步无锁）或 `M3` `FAKE_AGENT_STUB` 冲突时，下一轮立即触发 `L5` 点名原词当面对质。

### M7-DES-04：反实时 AI 提词器动力学与 25 秒快问快答打断
- 检出典型提词器特征（如 `first_token_latency_ms >= 4200ms` 静默后一次性吐出分点长文 `>= 260` 字，或单轮切屏+粘贴）时，当轮记 `teleprompter_flag=True`，**下一轮强制切入 `RAPID_FIRE_25S`（限时 25 秒）**，发出绑定上一轮刚提参数的跨轮指代或封底量级心算短问，卡死外挂转写生成窗口。

```mermaid
sequenceDiagram
    participant C as 候选人 (语音/文字 + 微白板)
    participant EV as IndependentEvaluator (反越狱/动力学/只降不升)
    participant PL as TacticalPlanner (L1-L5 漏斗/诱饵/25s 打断)
    participant AC as InterviewerActor (零写权只读发问)

    C->>EV: 本轮回答 + 白板草图 + TurnTelemetry
    EV->>PL: 裁决结论 + 提词器标记 + 跨材料冲突锚点
    PL->>AC: 只读 TacticalDirective (含是否切 RAPID_FIRE_25S)
    AC-->>C: 自然技术追问 (候选人端零红方标签泄露)
```
