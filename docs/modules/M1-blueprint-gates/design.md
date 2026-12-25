# M1 设计文档：可替换岗位蓝图与确定性硬门禁规则中心

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 可插拔岗位蓝图模型与 `ai-agent-engineer` 默认画像 | `M1-DES-01` | `M1-FN-01` / `M1-DEMO-01` | `M1-IMPL-01` / `M1-TC-01` |
| 动态岗位热替换、版本快照与 SQLite 持久化 | `M1-DES-02` | `M1-FN-02` / `M1-DEMO-02` | `M1-IMPL-02` / `M1-TC-02` |
| 确定性硬门禁规则注册表与启发式信号禁入边界 | `M1-DES-03` | `M1-FN-03` / `M1-DEMO-03` | `M1-IMPL-03` / `M1-TC-03` |

---

## 1. 模块定位与严格边界

- **职责**：作为全系统的“评估标尺与底线配置真源”，管理所有岗位画像（`JobBlueprint`）及确定性硬淘汰规则定义（`HardGateRule`），向 `M3/M4/M6/M7` 输出不可变的 `BlueprintSnapshot`。
- **明确不做什么（Non-Goals）**：
  - 不读取、不存储任何候选人简历或个人数据；
  - 不执行候选人打分（算分与门禁触发归属 `M4`，`M1` 仅管理规则定义与纯函数判定契约）。

---

## 2. 核心架构机制设计

### M1-DES-01：岗位蓝图全参数解耦模型（零硬编码单一岗位）
- 每个岗位蓝图完整封装 6 类领域标尺：
  1. `rubric_dimensions`：评分维度、权重（总和自动归一化校验为 `100.0`）及 `0..3` 四档行为锚点描述；
  2. `tech_release_catalog`：该领域关键技术首次公开发布年月字典（供 `M3` 检测履历技术穿越）；
  3. `template_skeletons`：该领域常见培训班/教程套皮项目语义骨架（供 `M3` MinHash 反套皮比对）；
  4. `hard_requirements`：显式配置的确定性客观硬底线（默认置空防误杀，按需显式开启）；
  5. `thresholds` & `outbound_mode`：能力及格线、真实性灰区线、笔试及格线及 `APPROVAL_GATE / FULL_AUTO` 发函模式；
  6. `exam_cartridge_id` & `interview_playbook_id`：绑定的下游题包与面试剧本标识。
- 默认内置 `ai-agent-engineer`（AI Agent 研发工程师）完整五维蓝图，开箱即用。

### M1-DES-02：蓝图版本化快照（`BlueprintSnapshot`）
- 每次新增或修改岗位蓝图时自动递增 `version: int` 并落盘至 `m1_blueprints` 表。
- 下游 `M4/M6` 评估某位候选人时绑定当时的 `BlueprintSnapshot` 版本号，确保中途调整岗位及格线不会导致历史已评档案出现账本前后矛盾。

### M1-DES-03：确定性硬门禁注册表（防经验阈值误杀铁律）
- `HardGateRegistry` 严格只接纳**100% 确定性客观事实规则**，首期内置三项：
  1. `GATE_PROMPT_INJECTION`：文档含隐藏白字/微字号篡改注入信号；
  2. `GATE_BLUEPRINT_HARD_REQ`：违反蓝图显式开启的客观硬条件（如明确必含关键词或最低年限确定性不符）；
  3. `GATE_EXAM_EXPIRED`：笔试超过截止有效期未提交。
- **架构禁令**：严禁将同质化项目命中、无基线百分比、切屏次数等启发式概率信号注册进 `HardGateRegistry`。

```mermaid
flowchart LR
    Builtin["内置 ai-agent-engineer 蓝图"] --> Reg["M1 BlueprintStore (m1_blueprints)"]
    Admin["在线新建/修改其他岗位 (如后端/产品)"] --> Reg
    Reg -->|"冻结版本"| Snap["BlueprintSnapshot 只读信封"]
    Gates["M1 HardGateRegistry\n(3 条确定性硬规则 + 动态扩展口)"] --> Snap
```
