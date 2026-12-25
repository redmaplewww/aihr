# M0 设计文档：微内核、跨模块信封底座与工作流演示外壳

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 八大不可变跨模块信封契约 | `M0-DES-01` | `M0-FN-01` / `M0-DEMO-01` | `M0-IMPL-01` / `M0-TC-01` |
| 分模块独立表迁移与 SQLite WAL 核心 | `M0-DES-02` | `M0-FN-02` | `M0-IMPL-02` / `M0-TC-02` |
| 无状态公共安全原语（HMAC / 防注入 / LLM 网关） | `M0-DES-03` | `M0-FN-03` / `M0-DEMO-02` | `M0-IMPL-03` / `M0-TC-03` |
| 动态模块注册中心与工作流演示沙盘外壳 | `M0-DES-04` | `M0-FN-04` / `M0-DEMO-03` | `M0-IMPL-04` / `M0-TC-04` |

---

## 1. 模块定位与严格边界

- **职责**：提供零业务逻辑的微内核运行底座与浏览器端「九模块工作流全景拓扑与单模块步进演示外壳」，解决早期版本“所有业务耦合在 `schemas.py` / `db.py` / `pipeline.py` 且前端看不到工作流程”的结构痛点。
- **明确不做什么（Non-Goals）**：
  - 不实现任何具体岗位配置、简历解析、打分公式、笔试题包或面试话术；
  - 不定义业务私有表（仅提供 `ModuleMigrationRunner` 供 `M1..M8` 各自注册以 `m{i}_` 为前缀的专属表）。

---

## 2. 核心架构机制设计

### M0-DES-01：八大不可变跨模块信封契约（Immutable Envelopes）
- 所有跨模块传递的数据结构统一定义为 `frozen=True` 的 Pydantic v2 信封（详见 `00-BASELINE-CHARTER.md` 第二节：`BlueprintSnapshot`、`ParsedResumeEnvelope`、`ForensicLedgerEnvelope`、`ScoringRouteEnvelope`、`InvitationTokenEnvelope`、`ExamAssessmentEnvelope`、`InterviewAssessmentEnvelope`、`ExecutiveDossierEnvelope`）。
- **设计不变量**：消费方模块拿到的信封实例不可原地篡改（防隐式副作用污染）；每个信封携带 `schema_version: str = "1.0"` 与 `produced_at: str`。

### M0-DES-02：分模块独立表迁移与 SQLite WAL 连接内核
- 连接层统一强制执行 `PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON; PRAGMA busy_timeout=15000;`。
- 内核维护一张轻量迁移账本表 `m0_schema_migrations(module_id, version, applied_at)`；每个已挂载业务模块仅允许注册以自身前缀（如 `m2_`）命名的表，从架构上杜绝单文件 700 行全局 `db.py`。

### M0-DES-03：无状态公共安全与网关原语收口
- 将此前引起跨模块反向依赖（如面试模块反向导入笔试模块）的三个纯技术无状态工具下沉至内核：
  1. `security.py`：`HMAC-SHA256` 令牌签发与用途隔离验签（强制绑定 `purpose="EXAM" | "INTERVIEW"`，防跨阶段令牌混用）+ 通用提示词越狱模式纯函数检测 `detect_prompt_injection_text()`；
  2. `llm_gateway.py`：基于 `httpx` 状态码精确分类（`429/500/502/503/504/Timeout -> LLMTransientError`，`400/401/422 -> LLMContractError`，严禁 `'503' in str(err)` 子串误判）的 OpenAI 兼容客户端协议。

### M0-DES-04：动态模块插件装配与工作流演示沙盘协议
- 定义 `AIHRModuleDescriptor` 协议：`module_id` (`"M1".."M8"`)、`title`、`upstream_envelopes`、`produced_envelope`、`router` (`APIRouter`)、`migrations`、`list_demo_scenarios()`、`run_demo_scenario(scenario_id)`。
- **渐进点亮不变量**：当仅开发完 `M0`（或 `M0..M2`）时，未开发模块在拓扑图上诚实显示 `PENDING`（未挂载），已挂载模块自动点亮 `ACTIVE` 并可直接点击运行其 `demo_scenarios`，绝不因下游模块尚未开发而导致系统无法启动。

```mermaid
flowchart LR
    Boot["run_server.py 启动"] --> Reg["M0 ModuleRegistry 扫描已实现模块"]
    Reg --> Mig["按模块前缀独立执行 SQLite WAL 迁移"]
    Reg --> API["挂载 /api/m0/* 与各模块 /api/m{i}/*"]
    API --> UI["前端全景拓扑画布 /studio\n点亮已就绪模块 + 单步回放 Demo 信封流"]
```
