# M7 实现与任务下发单：免摄像头七层 AI 追问面试与前端防作弊护栏

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M7`（`m7_redblue_interview`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `security`, `llm_gateway`, `envelopes`）+ 通过 `M0` 消费 **`M5` `InvitationTokenEnvelope(INTERVIEW, SENT)`**、**`M1` `BlueprintSnapshot`**、**`M3` `ForensicLedgerEnvelope`**、**`M6` `ExamAssessmentEnvelope`**、**`M9` `KnowledgeBasePort`**，完赛发布 **`interview.completed`**（严禁直接 `import m1..m6, m8..m10`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m7_redblue_interview/**`（`__init__.py`, `playbooks.py`, `planner.py`, `actor.py`, `evaluator.py`, `anti_cheat.py`, `kiosk_protocol.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m7_redblue_interview/**`（`InterviewPage.tsx`, `WatermarkedQuestionCanvas.tsx`, `AntiCheatGuard.ts`, `M7StudioPanel.tsx`, `api.ts`）
  - `tests/modules/test_m7_redblue_interview.py`
  - 模块注册入口新增 `M7` 挂载与 `/interview/:token` 路由映射。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m6, m8..m10` 目录。
- **设计禁令（v2.0）**：严禁保留旧版 `25s` 限时快问打断机制。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M7-DES` / `M7-FN`）

- **专属私有表**：`m7_interview_sessions (interview_session_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, job_slug TEXT NOT NULL, interview_status TEXT NOT NULL, focus_violation_level TEXT NOT NULL, state_json TEXT NOT NULL, envelope_json TEXT, updated_at TEXT NOT NULL)`。
- **四项实现契约（`InterviewService(kernel, depot, handoff_bus, gateway)`）**：
  - **`M7-IMPL-01`（`M5` 令牌握手、免摄像头工作台与 AST 级三权物理隔离，`actor.py`, `service.py`）**：`start_session(token)` 必调 `depot.require_active_invitation(token, "INTERVIEW")`（未批复 `409`）；`actor.py`（绑定 `PRM-001`）经 AST 静态校验零写权、零库访问；前端 `camera_required=False` 且兼容 `!e.nativeEvent.isComposing`。
  - **`M7-IMPL-02`（七层四维立体深挖状态机 `D1..D7`，`planner.py`, `evaluator.py`）**：支持 `D1_OWNERSHIP` → `D2_SCALE_MATH` → `D3_SCAR_TRADEOFF` → `D4_COUNTERFACTUAL` → `D5_WHITEBOARD_PSEUDOCODE` → `D6_PRINCIPLE_BAIT` → `D7_CROSS_SOURCE_CONFRONT`；空话横向换招死磕，连续闪避锁死 `EVADED`；`evaluator.py`（绑定 `PRM-002`）坐实瑕疵只降不升（支撑 `M7-DEMO-01`）。
  - **`M7-IMPL-03`（四源跨关弹药对质与合理谬误辨伪，`playbooks.py`, `planner.py`）**：装配 `M3` 疑点与 `M9` 雷同摘要、`M3` 开源库 `git diff`、`M3` Docker 盲盒 `found_bugs[]` 与 `M6` `design_notes[]`；发现矛盾自动切 `D7_CROSS_SOURCE_CONFRONT` 并精确引用源锚点（支撑 `M7-DEMO-02`）。
  - **`M7-IMPL-04`（三位一体前端防作弊护栏、可选 Kiosk 协议与完赛交接，`anti_cheat.py`, `kiosk_protocol.py`, `AntiCheatGuard.ts`, `WatermarkedQuestionCanvas.tsx`）**：
    - 前端实现禁复制/右键/快捷键 + Canvas 隐形水印题面 + `beforeinput`/`composition*` 粘贴与异常注入检测 + `resize` 分屏怀疑 + `fullscreenchange`/`blur`/`visibilitychange` 毫秒级遮罩暂停；
    - 后端聚合 `anti_cheat_events[]` 按 `M1 interview_focus_policy` 评定 `CLEAN | WARN | CRITICAL`（超限可触发自动收卷）；定义可插拔 `KioskClientProtocol` 接口供桌面锁壳扩展；
    - `/finish` 原子写入 `InterviewAssessmentEnvelope` 并发出 `interview.completed`（支撑 `M7-DEMO-03`）。

### REST 路由契约（前缀 `/api/m7`）
- `GET /api/m7/playbooks`
- `POST /api/m7/sessions/{token}/start`、`/turn`、`/anti-cheat-event`、`/finish`、`GET /api/m7/sessions/{token}`
- `GET /api/m7/demos`、`POST /api/m7/demos/{scenario_id}`（运行 `M7-DEMO-01`、`M7-DEMO-02`、`M7-DEMO-03`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m7_redblue_interview.py`）

| 用例编号 | 对齐需求 | 核心断言（含七层深挖、四源对质与三位一体防作弊验证） |
|---|---|---|
| `M7-TC-01` | `M7-DES-01`, `M7-FN-01` | AST 扫描验证 `actor.py` 零数据库与零跨模块导入；`PENDING_APPROVAL` 令牌开面返回 `409`；`SENT` 态成功开面且 `camera_required is False` |
| `M7-TC-02` | `M7-DES-02`, `M7-FN-02` | 验证 `D1..D7` 七层状态机：空话敷衍不跳题并锁死 `EVADED`；扎实回答平滑晋级至 `D4/D5`；坐实瑕疵后 `capability_delta <= 0`；**源码无旧版 `RAPID_FIRE_25S` 逻辑**；`M7-DEMO-01` 全绿 |
| `M7-TC-03` | `M7-DES-03`, `M7-FN-03` | 预置含开源 `git diff` 与 Docker 盲测 Bug 的 `M3` 信封和含 `design_notes` 的 `M6` 信封，验证 `D7` 准确引用上游锚点发起对质；诱饵辨伪 `BAIT_SWALLOWED / BAIT_DEFEATED` 准确；`M7-DEMO-02` 全绿 |
| `M7-TC-04` | `M7-DES-04`, `M7-FN-04` | 上报 `COPY_BLOCKED`、`IME_ANOMALY`、`SPLIT_SCREEN_SUSPECTED` 与连续 `FULLSCREEN_EXIT/WINDOW_BLUR` 后正确升级 `focus_violation_level` 为 `WARN`/`CRITICAL`；越狱输入 `INJECTION_BLOCKED` 零提分；`/finish` 发出 `interview.completed`；`M7-DEMO-03` 与前端构建全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m7_redblue_interview.py -v --tb=short
```
