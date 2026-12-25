# M7 实现与任务下发单：三权分立红蓝对抗面试引擎

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M7`（`m7_redblue_interview`）
- **前置依赖模块**：`M0`（信封、HMAC 验签、防越狱纯函数、LLM 网关）；只读消费 `M1/M3/M5/M6` 信封（**严禁 import `m6_adversarial_exam` 任何模块**！）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m7_redblue_interview/**`（`__init__.py`, `playbooks.py`, `planner.py`, `actor.py`, `evaluator.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m7_redblue_interview/**`（`InterviewPage.tsx`, `M7StudioPanel.tsx`, `TacticalRadarPane.tsx`, `api.ts`）
  - `tests/modules/test_m7_redblue_interview.py`
  - 模块注册入口新增 `M7` 挂载与 `/interview/:token` 路由映射。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m6, m8` 目录。

---

## 1. 接口签名与三权隔离红线（对齐 `M7-DES` / `M7-FN`）

- **专属表**：`m7_interview_sessions (interview_session_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, job_slug TEXT NOT NULL, interview_status TEXT NOT NULL, state_json TEXT NOT NULL, envelope_json TEXT, updated_at TEXT NOT NULL)`。
- **四项主干实现契约**：
  - **`M7-IMPL-01`（免摄像头混合面试间与三权物理隔离骨架，`actor.py`, `InterviewPage.tsx`）**：`actor.py` (`InterviewerActor`) 仅允许导入 `TacticalDirective` 与只读文本生成客户端，AST 静态扫描**严禁出现任何数据库、仓储或信封写引用**；前端显式免摄像头（`camera_required=False`），净化内部战术方括号标签，输入框 `onKeyDown` 强制校验 `!e.nativeEvent.isComposing`。
  - **`M7-IMPL-02`（五级剥洋葱确定性状态机与单向核证棘轮，`planner.py`, `evaluator.py`）**：空泛黑话触发同疑点 `L1->L2->L3` 连续下钻不跳题，连续 2 轮闪避锁死 `EVADED`；`IndependentEvaluator` 执行漏洞坐实后 `capability_delta <= 0`（只降不升）（与 `M7-IMPL-01` 共同支撑 `M7-DEMO-01`）。
  - **`M7-IMPL-03`（`L4` 合理谬误诱饵分水岭与 `L5` 跨材料供词当面对质，`playbooks.py`, `evaluator.py`）**：顺杆认领伪概念判 `BAIT_SWALLOWED`，当场驳斥判 `BAIT_DEFEATED`；口述参数与 `ExamAssessmentEnvelope.locked_commitments` 冲突时自动触发 `L5_CROSS_ARTIFACT_CONFRONT`（支撑 `M7-DEMO-02`）。
  - **`M7-IMPL-04`（反提词器动力学监测、25 秒限时快问打断与越狱免疫，`planner.py`, `service.py`）**：高首字延迟 + 切屏粘贴分点长文触发 `teleprompter_flag=True` 并将下一轮切入 `RAPID_FIRE_25S` (`25s` 倒计时条)；候选人越狱改分指令触发 `INJECTION_BLOCKED` 零提分（支撑 `M7-DEMO-03`）。
- **REST 路由契约（前缀 `/api/m7`）**：
  - `GET /api/m7/playbooks`
  - `POST /api/m7/sessions/{token}/start`、`/turn`、`/finish`、`GET /api/m7/sessions/{token}`
  - `GET /api/m7/demos`、`POST /api/m7/demos/{scenario_id}`（执行 `M7-DEMO-01`、`M7-DEMO-02`、`M7-DEMO-03`，返回每轮左右分屏完整战术状态快照）

---

## 2. 自动化测试矩阵（`tests/modules/test_m7_redblue_interview.py`）

| 用例编号 | 对齐需求 | 核心断言 |
|---|---|---|
| `M7-TC-01` | `M7-DES-01`, `M7-FN-01` | AST 扫描验证 `actor.py` 零数据库与零跨模块反向导入；未批复 `PENDING_APPROVAL` 面试令牌启动返回 `409`；`camera_required is False` |
| `M7-TC-02` | `M7-DES-02`, `M7-FN-02` | 空话回答触发同疑点 `funnel_level` 递增不跳题；连续 2 轮闪避锁定 `EVADED` 并切下一疑点；坐实瑕疵后后续回合 `capability_delta <= 0`（只降不升） |
| `M7-TC-03` | `M7-DES-03`, `M7-FN-03` | 顺杆认领诱饵判 `BAIT_SWALLOWED` 扣分，当场纠偏判 `BAIT_DEFEATED` 加真实性分；与 `ExamAssessmentEnvelope.locked_commitments` 参数矛盾触发 `L5_CROSS_ARTIFACT_CONFRONT` |
| `M7-TC-04` | `M7-DES-04`, `M7-FN-04` | `5200ms` 延迟 + 分点长文 + 切屏粘贴触发 `teleprompter_flag=True` 且下一轮返回 `RAPID_FIRE_25S` (`25s`)；越狱输入触发 `INJECTION_BLOCKED` 零提分；前端 `isComposing` / 零战术词泄露与 `M7-DEMO-01..03` 全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m7_redblue_interview.py -v --tb=short
```
