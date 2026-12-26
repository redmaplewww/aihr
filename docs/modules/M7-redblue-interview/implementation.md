# M7 实现与任务下发单：免摄像头五维全息人物侧写自由追问面试

## 0. 三档双向对齐与隔离边界

- **模块编号**：`M7`（`m7_redblue_interview`）
- **写集白名单**：`backend/aihr/modules/m7_redblue_interview/**`、`frontend/src/modules/m7_redblue_interview/**`、`tests/modules/test_m7_redblue_interview.py`（严禁横向 `import m1..m6, m8..m10`）。
- **设计禁令（v2.6）**：严禁保留 `RAPID_FIRE_25S` 与 `D5_WHITEBOARD_PSEUDOCODE` 僵化伪代码环节；随境八股严禁超过 2 次且严禁连续两轮触发。

---

## 1. 核心契约（`ai-agent-holistic-freeflow-v2`）

- **`M7-IMPL-01`**：`start_session(token)` 强制 `depot.require_active_invitation(token, "INTERVIEW")`；`actor.py` 通过 AST 零数据库/零跨模块导入检查；`_public_view()` 严禁向候选人泄漏 `intent_tag`、`person_portrait` 或内部评语。
- **`M7-IMPL-02`**：`planner.py` 维护五维清晰度账本 `facet_ledger` 与 `plan_next_freeflow_move(...)`（无固定层级序列，6～9 轮摸清自主收官，10 轮硬上限）；`evaluator.py` 产出 `habit_signal`、`personality_signal`、`knowledge_signal`、`facet_deltas` 与 `build_person_portrait(...)`。
- **`M7-IMPL-03`**：`assemble_four_source_ammo` 生成 `persona_archetype`、`exam_behavior_summary` 与带 `anchor_id` 的四源锚点；管理端 `GET /api/m7/admin/transcripts[/{candidate_id}]` 返回 `person_portrait`、`turns`、`score_trajectory`、`ammo`、`anti_cheat_events`。
- **`M7-IMPL-04`**：三位一体前端护栏与 `InterviewAssessmentEnvelope.person_portrait` 封存并触发 `interview.completed` 供 `M8`/`M10` 消费。

---

## 2. 自动化测试矩阵（`tests/modules/test_m7_redblue_interview.py`）

| 用例编号 | 对齐需求 | 核心断言 |
|---|---|---|
| `M7-TC-01` | `M7-DES-01`, `M7-FN-01` | AST 检查 `actor.py` 零库零跨模块导入；全目录零 `RAPID_FIRE_25S` 与零 `D5_WHITEBOARD_PSEUDOCODE`；未激活 `409`；`camera_required is False` |
| `M7-TC-02` | `M7-DES-02`, `M7-FN-02` | 自由多轮追问下，空话追击扣分、随境八股 `<=2` 且不连续、`person_portrait` 完整包含 5 维得分与习惯/性格/知识结构卡 |
| `M7-TC-03` | `M7-DES-03`, `M7-FN-03` | 四源底案与糟糕架构提议辨伪（`BAIT_DEFEATED` vs `BAIT_SWALLOWED` 只降不升）；管理端 transcript 返回 `person_portrait` 与走势折线 |
| `M7-TC-04` | `M7-DES-04`, `M7-FN-04` | 越狱 `INJECTION_BLOCKED` 零提分；三位一体防作弊升级 `CRITICAL`；完赛发射 `interview.completed`；`M7-DEMO-01..03` 全绿 |
