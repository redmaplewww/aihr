# M1 设计文档：岗位要求与淘汰红线配置

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 可插拔岗位蓝图模型与 `ai-agent-engineer` 默认标尺 | `M1-DES-01` | `M1-FN-01` / `M1-DEMO-01` | `M1-IMPL-01` / `M1-TC-01` |
| 动态岗位热替换、版本快照持久化与向 `EnvelopeDepot` 交接发布 | `M1-DES-02` | `M1-FN-02` / `M1-DEMO-02` | `M1-IMPL-02` / `M1-TC-02` |
| 确定性硬门禁注册表与向 `M0` 暴露只读求值端口 | `M1-DES-03` | `M1-FN-03` / `M1-DEMO-03` | `M1-IMPL-03` / `M1-TC-03` |

---

## 1. 模块定位与上下游交接耦合契约

- **核心职责**：全系统的**评测标尺与硬底线唯一真源**。管理岗位画像（`JobBlueprint`）与确定性硬淘汰规则（`HardGateRule`）。
- **上游依赖输入**：仅依赖 `M0` 微内核（`SQLiteKernel`、`EnvelopeDepot`、`HandoffBus`）。
- **向下游输出的交接契约与耦合波及面（改本模块必核查）**：
  1. **向 `M0 EnvelopeDepot` 发布 `BlueprintSnapshot(vN)` 并广播 `blueprint.published` 事件**：
     - **`M2` 强依赖**：公开投递与批量导入前调用 `depot.require_blueprint(job_slug)` 核验岗位存在并绑定 `blueprint_version`；
     - **`M3` 强依赖**：读取 `tech_release_catalog`（查技术年代穿越）与 `template_skeletons`（查 LSH 换壳教程套皮）；
     - **`M4` 强依赖**：读取 `rubric_dimensions`（六维评分权重（含单维度上限 `max_dim_weight <= 25%`））和 `thresholds{pass_cap, gray_auth, max_dim_weight}`；
     - **`M5` 强依赖**：读取 `outbound_mode`（`APPROVAL_GATE` / `FULL_AUTO`）；
     - **`M6` / `M7` / `M8` / `M9` / `M10` 强依赖**：分别读取 `exam_cartridge_id`（默认 `ai-agent-lightweight-v1`、`exam_duration_minutes=18`）+ `thresholds.exam_pass`、`interview_playbook_id` + `interview_focus_policy{warn_limit, critical_limit}` 及岗位定级基准。
  2. **向 `M0 EnvelopeDepot` 注册 `HardGateEvaluatorPort` 只读门禁求值端口**：供 `M4`（初筛白字注入/硬底线核查）与 `M6`（笔试逾期硬门禁）通过内核端口调用，无需跨模块直接 `import m1`。
- **明确不做什么（Non-Goals）**：不存储任何候选人简历或个人隐私，不直接改写下游任何候选人状态表。

---

## 2. 核心架构机制设计

### M1-DES-01：岗位蓝图全参数解耦模型（零硬编码单一岗位）
- 每个岗位蓝图完整封装 6 类下游交接标尺：`rubric_dimensions`（权重和强制校验归一化 `100.0`）、`tech_release_catalog`、`template_skeletons`、`hard_requirements`（默认置空防误杀）、`thresholds` & `outbound_mode`、`exam_cartridge_id` & `interview_playbook_id`。
- 启动时幂等初始化内置 `ai-agent-engineer`（AI Agent 研发工程师）`v1` 快照并同步写入 `M0 EnvelopeDepot`。

### M1-DES-02：版本化快照持久化与双写交接同步
- 每次新增或修改岗位蓝图时，在 `m1_blueprints` 表将 `version = prev.version + 1` 落盘，**并在同一事务/流程中调用 `depot.publish_blueprint(snapshot)` + `handoff_bus.emit("blueprint.published")`**。
- 历史已评候选人信封保留当时的 `blueprint_version`，确保中途修改岗位及格线不会破坏既有档案账本自洽性。

### M1-DES-03：确定性硬门禁注册表与内核端口暴露
- `HardGateRegistry` 严格只接纳 **100% 确定性客观事实规则**（首期内置 `GATE_PROMPT_INJECTION`、`GATE_BLUEPRINT_HARD_REQ`、`GATE_EXAM_EXPIRED`），严禁将同质化命中、无基线百分比或切屏延迟等启发式信号混入硬门禁。
- 模块挂载时调用 `depot.register_hard_gate_evaluator(registry.evaluate_all)` 向全系统暴露只读求值能力。

```mermaid
flowchart LR
    Admin["内置 ai-agent-engineer\n或在线新建/热更新岗位"] --> Store["M1 BlueprintStore\n(私有表 m1_blueprints)"]
    Store -->|"publish_blueprint(vN)\n+ emit(blueprint.published)"| Depot["M0 EnvelopeDepot\n跨模块信封交接仓"]
    Gates["M1 HardGateRegistry\n(3 条确定性硬规则)"] -->|"register_hard_gate_evaluator"| Depot
    Depot -->|"强类型标尺与门禁交接"| Down["下游消费模块:\nM2 / M3 / M4 / M5 / M6 / M7 / M8"]
```
