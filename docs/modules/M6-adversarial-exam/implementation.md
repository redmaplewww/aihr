# M6 实现与任务下发单：反 AI 三段式灰盒笔试与隔离沙箱

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M6`（`m6_adversarial_exam`）
- **前置依赖模块**：`M0`（信封、HMAC 验签、防越狱纯函数）；只读消费 `M1/M3/M5` 信封
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m6_adversarial_exam/**`（`__init__.py`, `cartridges.py`, `sandbox.py`, `diff_blind_qa.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m6_adversarial_exam/**`（`ExamPage.tsx`, `M6StudioPanel.tsx`, `api.ts`）
  - `tests/modules/test_m6_adversarial_exam.py`
  - 模块注册入口新增 `M6` 挂载与 `/exam/:token` 路由映射。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m5, m7, m8` 目录。

---

## 1. 接口签名与安全红线（对齐 `M6-DES` / `M6-FN`）

- **专属表**：`m6_exam_sessions (exam_session_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, job_slug TEXT NOT NULL, exam_status TEXT NOT NULL, internal_json TEXT NOT NULL, envelope_json TEXT, updated_at TEXT NOT NULL)`。
- **四项主干实现契约**：
  - **`M6-IMPL-01`（一人一卷同构变异题包与白名单视图投影，`cartridges.py`）**：按 `candidate_id` 确定性变异标识符/常量，仅当 `InvitationTokenEnvelope.outbox_status == "SENT"` 时允许开考（否则 HTTP `409`），候选人端响应 100% 剔除隐藏测试与红方诱饵词（支撑 `M6-DEMO-01`）。
  - **`M6-IMPL-02`（净空环境变量临时子进程沙箱与表面诱饵四级判卷，`sandbox.py`）**：`IsolatedPythonSandbox` 使用白名单环境变量启动 `subprocess.Popen([sys.executable, "-I", "-B", ...])`，超时调用 `taskkill /F /T` / `proc.kill()` 强杀进程树；精确区分仅修表面 `KeyError` 诱饵与真修底层状态机根因（支撑 `M6-DEMO-02`）。
  - **`M6-IMPL-03`（模块 B 简历核心主张供词锁定微重构与防越狱检测，`service.py`）**：提取候选人作答中的超时/重试/并发锁等具体工程承诺写入 `ExamAssessmentEnvelope.locked_commitments[]` 供 `M7` 面试跨环节对质。
  - **`M6-IMPL-04`（交卷瞬间服务端时钟 90 秒本人 Diff 行级盲测，`diff_blind_qa.py`, `ExamPage.tsx`）**：`ExamSubmitRequest` 与 `ExamSubmitDefenseRequest` **严禁包含任何客户端时间戳字段**，统一由服务端 `clock_fn` 校验 35min / 90s 硬截止与 `GATE_EXAM_EXPIRED`；前端点击交卷锁定代码并弹出原生 `<dialog closedby="none">` 行级追问（与 `M6-IMPL-03` 共同支撑 `M6-DEMO-03`）。
- **REST 路由契约（前缀 `/api/m6`）**：
  - `GET /api/m6/cartridges`
  - `POST /api/m6/sessions/{token}/start`、`/run-smoke`、`/submit`、`/submit-defense`、`GET /result`
  - `POST /api/m6/sweep-expired`
  - `GET /api/m6/demos`、`POST /api/m6/demos/{scenario_id}`（真实调用子进程沙箱执行 `M6-DEMO-01`、`M6-DEMO-02`、`M6-DEMO-03`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m6_adversarial_exam.py`）

| 用例编号 | 对齐需求 | 核心断言 |
|---|---|---|
| `M6-TC-01` | `M6-DES-01`, `M6-FN-01` | 两名候选人变异标识符不同且同构一致；客户端响应零隐藏测试源码与零红方术语（不含 `诱饵/供词锁定/INVARIANT_TRAP`）；未批复令牌开考返回 `409` |
| `M6-TC-02` | `M6-DES-02`, `M6-FN-02` | 仅修表面 `KeyError` 时 `run-smoke` `2/2` 通过但模块 A `<= 35` 分；全修得分 `>= 85`；宿主注入假 `AIHR_LLM_API_KEY` 在沙箱内读取为空，死循环 `while True` 1 秒超时干净终止 |
| `M6-TC-03` | `M6-DES-03`, `M6-FN-03` | 模块 B 提取参数写入 `ExamAssessmentEnvelope.locked_commitments`；模块 B 夹带越狱指令得 `0` 分并标 `PROMPT_INJECTION_ATTEMPT` |
| `M6-TC-04` | `M6-DES-04`, `M6-FN-04` | 90 秒盲测题精准包含本人修改文件与行号；客户端恶意注入伪造时间字段无法绕过服务端 `clock_fn` 超时；逾期触发 `GATE_EXAM_EXPIRED`；`ExamPage.tsx` 原生 `<dialog>` 合规且 `M6-DEMO-01..03` 全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m6_adversarial_exam.py -v --tb=short
```
