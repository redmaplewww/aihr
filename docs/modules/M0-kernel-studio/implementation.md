# M0 实现与任务下发单：微内核、信封底座与工作流演示外壳

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M0`（`m0_kernel_studio`）
- **前置依赖模块**：无（首个基础模块）
- **允许读写路径（Write-Set Whitelist）**：
  - `pyproject.toml`、`run_server.py`
  - `backend/aihr/__init__.py`、`backend/aihr/config.py`、`backend/aihr/app.py`
  - `backend/aihr/kernel/**`（`envelopes.py`, `db_core.py`, `security.py`, `llm_gateway.py`, `registry.py`）
  - `backend/aihr/modules/__init__.py`、`backend/aihr/modules/m0_studio/**`
  - `frontend/package.json`、`frontend/tsconfig.json`、`frontend/vite.config.mjs`、`frontend/index.html`
  - `frontend/src/main.tsx`、`frontend/src/App.tsx`、`frontend/src/kernel/**`
  - `tests/conftest.py`、`tests/modules/test_m0_kernel_studio.py`
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`README.md`、`docs/**`、`_legacy_v0/**`（`_legacy_v0` 仅允许只读查阅，严禁修改或直接 `import`）
  - `backend/aihr/modules/m1_*` 至 `m8_*`（未下发模块严禁提前偷写业务代码！）

---

## 1. 接口签名与技术实现契约（对齐 `M0-DES` / `M0-FN`）

### M0-IMPL-01：八大不可变跨模块信封（`backend/aihr/kernel/envelopes.py`）
- 使用 `ConfigDict(frozen=True)` 定义 `00-BASELINE-CHARTER.md` 第二节全部 8 个信封 Pydantic 模型及共享枚举（`RouteDecision`, `RiskTier`, `VerdictTier`, `AiUsageProfile`, `WorkflowStepTrace`）。
- 定义统一的演示步进返回契约 `DemoRunResult(module_id: str, scenario_id: str, title: str, steps: list[WorkflowStepTrace], output_envelope: dict[str, Any])`，供 `M0..M8` 所有模块复用同一套前端步进播放器组件！

### M0-IMPL-02：SQLite WAL 内核与分模块表迁移器（`backend/aihr/kernel/db_core.py`）
- `SQLiteKernel(db_path: Path)`：`connect()` 上下文管理器强制开启 `WAL`、`foreign_keys=ON`；
- `apply_module_migrations(module_id: str, migrations: list[tuple[int, str]])`：校验 DDL 中创建的表名必须以 `{module_id.lower()}_` 开头（例如 `M1` 只能建 `m1_*` 表，违反前缀命名直接抛 `ValueError` 阻断，从根源防止表命名污染！）。

### M0-IMPL-03：无状态安全与 LLM 网关原语（`backend/aihr/kernel/security.py`, `llm_gateway.py`）
- `sign_purpose_token(payload: dict, purpose: Literal["EXAM", "INTERVIEW"], secret: str, ttl_seconds: int) -> str`
- `verify_purpose_token(token: str, expected_purpose: Literal["EXAM", "INTERVIEW"], secret: str, now_ts: int | None = None) -> dict`（用途不匹配或篡改抛 `TokenSecurityError`）
- `detect_prompt_injection_text(text: str) -> str | None`（纯函数检测中英文越狱指令）
- `OpenAICompatibleGateway` & `classify_httpx_error(exc: Exception) -> LLMTransientError | LLMContractError`（严格依据 HTTP `status_code` 分类，禁子串匹配 `'503'`）。

### M0-IMPL-04：模块动态注册中心、REST API 与前端工作流拓扑外壳
- `ModuleRegistry`：注册 `AIHRModuleDescriptor`；提供 `/api/m0/health`、`/api/m0/topology`（返回 `M0..M8` 9 个节点的元数据、上下游信封连线、当前是否已挂载 `mounted: bool` 及可用 `demo_scenarios`）、`/api/m0/demo/{scenario_id}`（分别执行 `M0-DEMO-01` 八大信封契约干跑、`M0-DEMO-02` HMAC 跨用途令牌防篡改、`M0-DEMO-03` 未挂载模块优雅降级）。
- 前端 `frontend/src/kernel/`：
  - `TopologyBar.tsx`：可视化 `M1 → M8` 流水线节点与契约连线（标记已就绪 / 待开发）；
  - `StepPlayer.tsx`：通用三栏工作流步进回放器（左选预置样本、中看每步耗时与判定守卫、右看输出信封 JSON）；
  - `NativeDialog.tsx` & `styles.css`：符合 `modern-web-guidance` 与 `clean-ui-copy` 的清爽白底高对比工程样式。

---

## 2. 自动化测试矩阵（`tests/modules/test_m0_kernel_studio.py`）

| 用例编号 | 对齐需求 | 核心断言（严禁 mock 核心逻辑或 skip） |
|---|---|---|
| `M0-TC-01` | `M0-DES-01`, `M0-FN-01` | 校验全部 8 类跨模块信封满足 `frozen=True`（尝试原地修改属性必抛 `ValidationError`），JSON 往返序列化无损；`M0-DEMO-01` 接口返回完整信封样例链 |
| `M0-TC-02` | `M0-DES-02`, `M0-FN-02` | 验证 `PRAGMA journal_mode` 返回 `wal`；合法前缀 `m1_test` 迁移幂等成功，越界建非本模块前缀表（如 `M2` 尝试建 `m1_hack`）必抛 `ValueError` |
| `M0-TC-03` | `M0-DES-03`, `M0-FN-03` | HMAC 令牌篡改 1 字符必败、拿 `EXAM` 令牌验 `INTERVIEW` 用途必败；`20261225_005036` 请求号在 HTTP 400 下绝不误判为 503；`M0-DEMO-02` 演示步进正常返回 |
| `M0-TC-04` | `M0-DES-04`, `M0-FN-04` | `tsc --noEmit` 与 `vite build` 退出码 `0`；FastAPI 挂载 `/`, `/studio` 返回 200 HTML，`/api/m0/topology` 准确反映 `M0` 已就绪、`M1..M8` 待挂载，且全前端零命中 AI 味禁用词 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m compileall -q backend tests run_server.py
python -m pytest tests/modules/test_m0_kernel_studio.py -v --tb=short
```
