# M7 实现与任务下发单：三权分立红蓝对抗面试与跨阶段供词对质引擎

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M7`（`m7_redblue_interview`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `security`, `llm_gateway`, `envelopes`）+ 通过 `M0 EnvelopeDepot` 强依赖握手消费 **`M5` `InvitationTokenEnvelope(INTERVIEW, SENT)`**、**`M1` `BlueprintSnapshot`**、**`M3` `ForensicLedgerEnvelope`**、**`M6` `ExamAssessmentEnvelope(locked_commitments[])`**，完赛发布 **`interview.completed`** 事件自动触发 `M8`（严禁直接 `import m1..m6, m8`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m7_redblue_interview/**`（`__init__.py`, `playbooks.py`, `planner.py`, `actor.py`, `evaluator.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m7_redblue_interview/**`（`InterviewPage.tsx`, `M7StudioPanel.tsx`, `TacticalRadarPane.tsx`, `api.ts`）
  - `tests/modules/test_m7_redblue_interview.py`
  - 模块注册入口新增 `M7` 挂载与 `/interview/:token` 路由映射。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m6, m8` 目录。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M7-DES` / `M7-FN`）

- **专属私有表**：`m7_interview_sessions (interview_session_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, job_slug TEXT NOT NULL, interview_status TEXT NOT NULL, state_json TEXT NOT NULL, envelope_json TEXT, updated_at TEXT NOT NULL)`。
- **四项主干与上下游交接契约（`InterviewService(kernel, depot, handoff_bus, gateway)`）**：
  - **`M7-IMPL-01`（`M5` 激活令牌前置握手、免摄像头混合台与 AST 级三权物理隔离，`actor.py`, `service.py`, `InterviewPage.tsx`）**：`start_session(token)` 第一步必调 **`invite = depot.require_active_invitation(token, "INTERVIEW")`**（非 `SENT` 态抛 `HandoffPreconditionError` -> HTTP `409`），并从 `depot` 拉齐 `blueprint`、`forensic_env = depot.get_forensic_ledger(cid)` 与 `exam_env = depot.get_exam_assessment(cid)`；`actor.py`（绑定 `PRM-001`）经 AST 静态校验严禁出现任何数据库、仓储或信封写引用；前端 `camera_required=False` 且输入框校验 `!e.nativeEvent.isComposing`。
  - **`M7-IMPL-02`（承接 `M3` 疑点的五级剥洋葱状态机与单向核证棘轮，`planner.py`, `evaluator.py`）**：将 `M3` `initial_hypotheses[]` 装入状态机，空话同题升层不跳题，连续 2 轮闪避锁死 `EVADED`；`evaluator.py`（绑定 `PRM-002`）执行坐实瑕疵后 `capability_delta <= 0`（支撑 `M7-DEMO-01`）。
  - **`M7-IMPL-03`（合理谬误诱饵分水岭与承接 `M3/M6` 的 `L5` 跨材料当面对质，`playbooks.py`, `evaluator.py`）**：识别 `BAIT_SWALLOWED` / `BAIT_DEFEATED`；实时比对回答与 **`M6` `exam_env.locked_commitments[]`** 及 **`M3` `FAKE_AGENT_STUB`**，一旦矛盾立即将下一轮 `TacticalDirective` 切为 `L5_CROSS_ARTIFACT_CONFRONT` 并注入冲突锚点原话（支撑 `M7-DEMO-02`）。
  - **`M7-IMPL-04`（反提词器动力学 25s 快问打断、越狱免疫与 `interview.completed` 交接发布，`planner.py`, `service.py`）**：命中高首字延迟+长文/切屏粘贴时置 `teleprompter_flag=True` 并切 `RAPID_FIRE_25S` (`25s`)；越狱输入标 `INJECTION_BLOCKED` 零提分；`finish_session` 原子调用 **`depot.publish_envelope("InterviewAssessmentEnvelope", ...)` + `handoff_bus.emit("interview.completed", "M7", candidate_id)`** 自动触发 `M8` 合成终审卷宗（支撑 `M7-DEMO-03`）。

### REST 路由契约（前缀 `/api/m7`）
- `GET /api/m7/playbooks`
- `POST /api/m7/sessions/{token}/start`、`/turn`、`/finish`、`GET /api/m7/sessions/{token}`
- `GET /api/m7/demos`、`POST /api/m7/demos/{scenario_id}`（执行 `M7-DEMO-01`、`M7-DEMO-02`、`M7-DEMO-03`，返回四段式及左右分屏战术状态快照）

---

## 2. 自动化测试矩阵（`tests/modules/test_m7_redblue_interview.py`）

| 用例编号 | 对齐需求 | 核心断言（含 `M5/M3/M6 -> M7 -> M8` 跨关交接验证） |
|---|---|---|
| `M7-TC-01` | `M7-DES-01`, `M7-FN-01` | AST 扫描验证 `actor.py` 零数据库与零跨模块导入；`EnvelopeDepot` 中 `PENDING_APPROVAL` 面试令牌开面返回 `409`；`SENT` 态成功开面且 `camera_required is False` |
| `M7-TC-02` | `M7-DES-02`, `M7-FN-02` | 自动装载 `EnvelopeDepot` 中 `M3` 的 `HYP-*` 疑点；空话触发同题 `funnel_level` 递增不跳题，连续 2 轮闪避锁死 `EVADED`；坐实瑕疵后后续回合 `capability_delta <= 0` |
| `M7-TC-03` | `M7-DES-03`, `M7-FN-03` | **预先向 `EnvelopeDepot` 写入含 `locked_commitments=["timeout=500ms 同步锁"]` 的 `M6` 信封，验证候选人口述“20ms 异步无锁”时精准触发 `L5_CROSS_ARTIFACT_CONFRONT` 引用笔试供词**；吞诱饵判 `BAIT_SWALLOWED`、驳斥判 `BAIT_DEFEATED` |
| `M7-TC-04` | `M7-DES-04`, `M7-FN-04` | `5200ms` 延迟+分点长文+切屏粘贴触发 `teleprompter_flag=True` 且下一轮切 `RAPID_FIRE_25S` (`25s`)；越狱输入 `INJECTION_BLOCKED` 零提分；**`/finish` 断言写入 `EnvelopeDepot` 并发出 `interview.completed` 交接事件**；前端 `isComposing` 与 `M7-DEMO-01..03` 全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m7_redblue_interview.py -v --tb=short
```
