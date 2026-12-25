# M6 实现与任务下发单：反 AI 三段式灰盒笔试、隔离沙箱与供词回流交接

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M6`（`m6_adversarial_exam`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `security`, `envelopes`）+ 通过 `M0 EnvelopeDepot` 强依赖握手消费 **`M5` `InvitationTokenEnvelope(EXAM, SENT)`**、**`M1` `BlueprintSnapshot` & `HardGateEvaluatorPort`**、**`M3` `ForensicLedgerEnvelope`**，完赛发布 **`exam.graded`** 事件交接 `M5/M7/M8`（严禁直接 `import m1..m5, m7, m8`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m6_adversarial_exam/**`（`__init__.py`, `cartridges.py`, `sandbox.py`, `diff_blind_qa.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m6_adversarial_exam/**`（`ExamPage.tsx`, `M6StudioPanel.tsx`, `api.ts`）
  - `tests/modules/test_m6_adversarial_exam.py`
  - 模块注册入口新增 `M6` 挂载与 `/exam/:token` 路由映射。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m5, m7, m8` 目录。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M6-DES` / `M6-FN`）

- **专属私有表**：`m6_exam_sessions (exam_session_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, job_slug TEXT NOT NULL, exam_status TEXT NOT NULL, internal_json TEXT NOT NULL, envelope_json TEXT, updated_at TEXT NOT NULL)`。
- **四项主干与上下游交接契约（`ExamService(kernel, depot, handoff_bus, clock_fn)`）**：
  - **`M6-IMPL-01`（`M5` 激活令牌前置握手、同构变异装卷与白名单投影，`cartridges.py`, `service.py`）**：`start_session(token)` 第一步必调 **`invite = depot.require_active_invitation(token, "EXAM")`**（非 `SENT` 态直接抛 `HandoffPreconditionError` -> HTTP `409`），随后调 `depot.require_blueprint(invite.job_slug)` 与 `depot.get_forensic_ledger(invite.candidate_id)` 组装一人一卷同构变异考卷；客户端响应 100% 剔除隐藏断言与红方术语（支撑 `M6-DEMO-01`）。
  - **`M6-IMPL-02`（白名单净空临时子进程沙箱与表面诱饵四级判卷，`sandbox.py`）**：`IsolatedPythonSandbox` 使用白名单净空环境变量启动 `subprocess.Popen([sys.executable, "-I", "-B", ...])`，超时调用进程树强杀；精确区分表面 `KeyError` 诱饵补丁（`<= 35` 分）与真根因全修（支撑 `M6-DEMO-02`）。
  - **`M6-IMPL-03`（承接 `M3` 疑点重构与 `LockedCommitment` 供词抽取，`service.py`）**：基于 `M3` 最高优疑点生成模块 B 题面；交卷经 `M0` 防越狱检测后提取超时/重试/锁机制参数写入 `ExamAssessmentEnvelope.locked_commitments[]` 供 `M7` 跨阶段对质。
  - **`M6-IMPL-04`（服务端时钟 `90s` 本人 Diff 盲测、逾期硬门禁与 `exam.graded` 回流交接，`diff_blind_qa.py`, `ExamPage.tsx`）**：请求 Schema **严禁包含任何客户端时间戳字段**，全程以服务端 `clock_fn` 判定 35min / 90s 截止与 `GATE_EXAM_EXPIRED`；前端采用原生 `<dialog closedby="none">`；完赛封卷原子调用 **`depot.publish_envelope("ExamAssessmentEnvelope", ...)` + `handoff_bus.emit("exam.graded", "M6", candidate_id)`**（自动触发 `M5` 面试函回流与 `M8` 阶段卷宗更新，与 `M6-IMPL-03` 共同支撑 `M6-DEMO-03`）。

### REST 路由契约（前缀 `/api/m6`）
- `GET /api/m6/cartridges`
- `POST /api/m6/sessions/{token}/start`、`/run-smoke`、`/submit`、`/submit-defense`、`GET /result`
- `POST /api/m6/sweep-expired`
- `GET /api/m6/demos`、`POST /api/m6/demos/{scenario_id}`（真实调用子进程沙箱执行 `M6-DEMO-01`、`M6-DEMO-02`、`M6-DEMO-03`，返回四段式 `DemoRunResult`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m6_adversarial_exam.py`）

| 用例编号 | 对齐需求 | 核心断言（含 `M5/M3 -> M6 -> M5/M7` 交接验证） |
|---|---|---|
| `M6-TC-01` | `M6-DES-01`, `M6-FN-01` | `EnvelopeDepot` 中令牌处于 `PENDING_APPROVAL` 时调 `/start` 必返回 HTTP `409`；置为 `SENT` 后开考成功，甲乙同构变异标识符不同，客户端响应零隐藏测试源码与零红方术语 |
| `M6-TC-02` | `M6-DES-02`, `M6-FN-02` | 仅修表面 `KeyError` 时 `run-smoke` `2/2` 通过但模块 A `<= 35` 分；全修 `>= 85` 分；宿主假 `AIHR_LLM_API_KEY` 在沙箱内读取为空，死循环 `while True` 1 秒超时干净强杀 |
| `M6-TC-03` | `M6-DES-03`, `M6-FN-03` | 模块 B 题面准确引用 `EnvelopeDepot` 中 `M3` 信封的核心疑点；提取的参数承诺封入 `depot.get_exam_assessment(cid).locked_commitments`；夹带越狱指令记 `0` 分标 `PROMPT_INJECTION_ATTEMPT` |
| `M6-TC-04` | `M6-DES-04`, `M6-FN-04` | 90 秒盲测题精准点名本人改动文件与行号，伪造客户端时间字段无法绕过服务端 `clock_fn`；逾期触发 `GATE_EXAM_EXPIRED`；**完赛过线断言发出 `exam.graded` 事件（与模拟/真实订阅者联动确认回流交接闭合）**；原生 `<dialog>` 与 `M6-DEMO-01..03` 全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m6_adversarial_exam.py -v --tb=short
```
