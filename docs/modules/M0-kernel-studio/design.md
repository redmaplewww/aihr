# M0 设计文档：系统底座与流程总控台（数据交接仓与自动流转调度）

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 十大不可变跨模块交接信封契约 | `M0-DES-01` | `M0-FN-01` / `M0-DEMO-01` | `M0-IMPL-01` / `M0-TC-01` |
| 分模块前缀表迁移与 SQLite WAL 核心 | `M0-DES-02` | `M0-FN-02` | `M0-IMPL-02` / `M0-TC-02` |
| 无状态公共安全原语（HMAC 用途隔离 / 防注入 / LLM 网关） | `M0-DES-03` | `M0-FN-03` / `M0-DEMO-02` | `M0-IMPL-03` / `M0-TC-03` |
| 跨模块信封交接仓 `EnvelopeDepot` 与双模事件总线 `HandoffBus` | `M0-DES-04` | `M0-FN-04` / `M0-DEMO-03` | `M0-IMPL-04` / `M0-TC-04` |
| 动态模块注册中心与四格交接拓扑演示外壳 | `M0-DES-05` | `M0-FN-05` / `M0-DEMO-04` | `M0-IMPL-05` / `M0-TC-05` |

---

## 1. 模块定位与全系统交接枢纽职责

- **核心职责**：作为 `M1..M10` 八大业务模块**唯一合法的契约与交接中枢**，既把各模块的内部计算逻辑与私有表物理隔离开（防全局大泥球），又通过统一的 **`EnvelopeDepot`（信封交接仓）** 与 **`HandoffBus`（阶段交接事件总线）** 把模块之间的上下游数据读取、前置状态握手与级联触发牢牢接通（防无交接断头孤岛）。
- **明确不做什么（Non-Goals）**：
  - 不在内核硬编码任何具体岗位评分权重、笔试题面或面试话术；
  - 不替业务模块维护内部中间态工作表（业务私有表归属各模块 `m1_*..m10_*`，内核仅维护跨模块正式交接仓 `m0_envelopes`、交接轨迹表 `m0_handoff_events` 与迁移账本 `m0_schema_migrations`）。

---

## 2. 上下游耦合关系与波及冲击面

- **上游输入**：接收 `M1..M10` 注册的模块描述符（`AIHRModuleDescriptor`）、`M1` 注册的 `HardGateEvaluatorPort`、以及各模块产出的 10 类不可变信封、9 类主干交接事件与 3 个内核只读端口。
- **下游消费者（全量耦合中心）**：`M1..M10` 全部单向依赖 `M0`（`CD-001..008 -> CD-000`）。**任何对 `M0` 信封字段签名或 `EnvelopeDepot` 前置握手语义的修改都会直接波及对应上下游模块，属于最高等级受保护契约**。

---

## 3. 核心架构机制设计

### M0-DES-01：十大不可变跨模块交接信封（Immutable Envelopes）
- 统一在 `backend/aihr/kernel/envelopes.py` 定义 `ConfigDict(frozen=True)` 的八大信封模型（详见 `00-BASELINE-CHARTER.md` 第二节），携带 `schema_version="1.0"` 与 `produced_at`。消费方模块拿到信封后不可原地篡改，彻底消除跨模块隐式副作用。

### M0-DES-02：分模块独立表迁移与 SQLite WAL 连接内核
- 连接层强制开启 `PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON; PRAGMA busy_timeout=15000;`。
- `apply_module_migrations(module_id, migrations)` 强制校验 DDL 表名前缀必须匹配 `{module_id.lower()}_`（如 `M3` 只能建 `m3_*` 表，越权建其他前缀表直接抛 `ValueError`）。

### M0-DES-03：无状态公共安全与网关原语收口
- `security.py`：`sign_purpose_token` / `verify_purpose_token`（强制绑定 `purpose="EXAM" | "INTERVIEW"` 防跨阶段令牌混用）+ `detect_prompt_injection_text()` 越狱指令纯函数检测。
- `llm_gateway.py`：严格按 HTTP `status_code` 区分 `LLMTransientError`（429/5xx/Timeout -> 交接停驻 `QUARANTINE_RETRY`）与 `LLMContractError`（400/401/422），严禁 `'503' in str(exc)` 子串误判。

### M0-DES-04：跨模块信封交接仓 `EnvelopeDepot` 与双模阶段交接总线 `HandoffBus`
- **`EnvelopeDepot`（`m0_envelopes`）**：
  - 统一提供 `publish_*` 封存接口与 `require_blueprint`、`require_parsed_resume(require_ok=True)`、`get_forensic_ledger`、`require_scoring_route`、`require_active_invitation(signed_token, expected_type)`、`get_exam_assessment`、`get_interview_assessment` 强类型前置读取接口，以及 `register_hard_gate_evaluator`、`register_knowledge_port`（供 `M9` 注册）与 `register_evolution_rule_port`（供 `M10` 注册）三大只读端口桥接。
  - **前置握手硬守卫**：当下游请求的信封尚未产出，或前置状态未达准入条件（如简历处于 `QUARANTINE_RETRY`、邀请函仍处于 `PENDING_APPROVAL` 未批复），统一抛出 `HandoffPreconditionError(missing_stage, expected_status, detail)`，全局映射为 **HTTP `409 Conflict`**。
- **`HandoffBus`（`m0_handoff_events`）**：
  - 支持 **`cascade=True`（正式自动级联）**：按 `M2(resume.parsed) -> M3(forensics.completed) -> M4(scoring.routed) -> M5(invitation.updated)` 与 `M6(exam.graded) -> M5(面试函回流) / M8`、`M7(interview.completed) -> M8` 自动调用已挂载下游订阅处理器；遇人工闸门或异常隔离自动停驻；若下游模块尚未开发挂载，记录 `status="AWAITING_DOWNSTREAM_MODULE"` 优雅停靠。
  - 支持 **`cascade=False`（单模块沙盘隔离喂入）**：允许任意单模块在独立临时 `EnvelopeDepot` 中预置上游种子信封运行回放，既能测本模块逻辑，又能验上下游交接契约。

### M0-DES-05：动态模块插件装配与四格交接演示外壳
- `ModuleRegistry` 汇总各模块的 `upstream_envelopes`、`produced_envelope`、`subscribed_events`、`emitted_events` 与挂载状态，生成完整有向交接拓扑图，驱动前端 `/studio` 统一四格沙盘组件。

```mermaid
flowchart LR
    Up["上游模块 Mx"] -->|"1. depot.publish(Envelope)\n2. bus.emit(event)"| Kernel["M0 微内核枢纽\nm0_envelopes + m0_handoff_events"]
    Kernel -->|"下游已挂载 & 守卫通过"| Down["自动级联触发下游模块 My\ndepot.require_*(前置握手)"]
    Kernel -->|"遇灰区 / APPROVAL_GATE / 乱码"| Halt["HALTED_AT_GATE\n停驻等待人工拍板或重传"]
    Kernel -->|"下游模块尚未下发开发"| Park["AWAITING_DOWNSTREAM_MODULE\n持久化交接记录零报错"]
```
