# M1 实现与任务下发单：岗位蓝图与确定性硬门禁规则中心

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M1`（`m1_blueprint_gates`）
- **前置依赖模块**：`M0`（仅允许 `from aihr.kernel... import ...`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m1_blueprint_gates/**`（`__init__.py`, `builtin_ai_agent.py`, `hard_gates.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m1_blueprint_gates/**`（`M1StudioPanel.tsx`, `BlueprintEditorDialog.tsx`, `api.ts`）
  - `tests/modules/test_m1_blueprint_gates.py`
  - 允许在 `backend/aihr/modules/__init__.py` 与 `frontend/src/App.tsx` 的模块注册表中新增 1 行 `M1` 挂载条目。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及其他任何 `m2..m8` 目录。

---

## 1. 接口签名与数据表契约（对齐 `M1-DES` / `M1-FN`）

### M1-IMPL-01：内置岗位蓝图快照与五维锚点标尺（`builtin_ai_agent.py`）
- 内置 `ai-agent-engineer` 默认 `BlueprintSnapshot(v1)`（5 个行为锚点评分维度、技术首发年代字典 `tech_release_catalog`、反套皮教程骨架 `template_skeletons`），并提供 `M1-DEMO-01` 四步装配演示。

### M1-IMPL-02：独立表持久化与热替换岗位存储（`store.py`）
- **专属表**：`m1_blueprints (slug TEXT PRIMARY KEY, version INTEGER NOT NULL, payload_json TEXT NOT NULL, updated_at TEXT NOT NULL)`。
- **核心类 `BlueprintStore`**：
  - `ensure_builtins() -> None`（幂等写入 `ai-agent-engineer` v1）
  - `list_snapshots() -> list[BlueprintSnapshot]`
  - `get_snapshot(slug: str) -> BlueprintSnapshot | None`
  - `upsert_blueprint(payload: BlueprintUpsertRequest) -> BlueprintSnapshot`（校验 `rubric_dimensions` 非空且权重合法，若已存在则 `version = prev.version + 1`），支撑 `M1-DEMO-02` 新岗位零代码热替换演示。

### M1-IMPL-03：确定性硬门禁注册表（`hard_gates.py`）
- 定义 `HardGateRuleProtocol` 与 `HardGateRegistry`：
  - 内置 `PromptInjectionGateRule` (`GATE_PROMPT_INJECTION`)、`BlueprintHardReqGateRule` (`GATE_BLUEPRINT_HARD_REQ`)、`ExamExpiredGateRule` (`GATE_EXAM_EXPIRED`)；
  - `register_rule(rule: HardGateRuleProtocol) -> None`、`evaluate_all(snapshot: BlueprintSnapshot, gate_input: HardGateCheckInput) -> list[HardGateHit]`，支撑 `M1-DEMO-03` 确定性硬拦截 vs 启发式信号边界对比演示。

### REST 路由契约（前缀 `/api/m1`）
- `GET /api/m1/blueprints`、`GET /api/m1/blueprints/{slug}`、`PUT /api/m1/blueprints/{slug}`
- `GET /api/m1/hard-gates`、`POST /api/m1/hard-gates/dry-run`
- `GET /api/m1/demos`、`POST /api/m1/demos/{scenario_id}`（执行 `M1-DEMO-01`、`M1-DEMO-02`、`M1-DEMO-03`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m1_blueprint_gates.py`）

| 用例编号 | 对齐需求 | 核心断言 |
|---|---|---|
| `M1-TC-01` | `M1-DES-01`, `M1-FN-01` | 启动即存在 `ai-agent-engineer` `BlueprintSnapshot`，包含 5 个锚定维度、技术年代字典与反套皮模板，`M1-DEMO-01` 步进追踪完整 |
| `M1-TC-02` | `M1-DES-02`, `M1-FN-02` | `PUT /api/m1/blueprints/distributed-backend` 新增岗位成功且持久化落库；二次更新同一岗位时 `version` 严格递增；非法空维度请求返回 HTTP `422` |
| `M1-TC-03` | `M1-DES-03`, `M1-FN-03` | 3 条内置硬门禁与动态 `register_rule` 均准确触发；无篡改但带同质化标签的输入在 `dry-run` 中返回 `hits=[]`（零误杀）；前端打包与 `clean-ui-copy` 检查全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m1_blueprint_gates.py -v --tb=short
```
