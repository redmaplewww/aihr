# M6 实现与任务下发单：45 分钟迷你 Agent 项目实战与场景问答

## 0. 隔离边界

- **模块编号**：`M6`（`m6_adversarial_exam`），严禁横向 `import m1..m5, m7..m10`。
- **关键修复**：`IsolatedPythonSandbox` 必须传 `-X utf8` 且在 Harness 中调用 `sys.stdout.reconfigure(encoding="utf-8")`，彻底根除 Windows `cp936` 中文乱码；`.zip` 解包必须阻断 zip-slip。

---

## 1. 核心契约与 REST 路由（前缀 `/api/m6`）

- `GET /api/m6/cartridges`
- `POST /api/m6/sessions/{token}/start`
- `GET /api/m6/sessions/{token}/starter-kit.zip`（下载迷你 Agent 脚手架）
- `POST /api/m6/sessions/{token}/upload-zip`（上传 `.zip` 项目包并防 zip-slip）
- `POST /api/m6/sessions/{token}/run-smoke`（运行公开 `SCN-1/SCN-2`，支持 `project_files` 或兼容 `code`）
- `POST /api/m6/sessions/{token}/submit`（5 场景黑盒 45 分 + LLM 架构审阅 25 分 + 3 题问答 30 分，直接 `GRADED` 发射 `exam.graded`）
- `GET /api/m6/sessions/{token}/result`
- `GET /api/m6/admin/papers`、`GET /api/m6/admin/papers/{candidate_id}`（返回 `project_files`、`project_brief`、`cases`、`blackbox_score`、`arch_review_score`、`arch_breakdown`、`arch_feedback`、`part2_questions`、`submitted_design_answers`、`design_breakdown`、`design_feedback`、`design_notes`）
- `POST /api/m6/sweep-expired`、`GET /api/m6/demos`、`POST /api/m6/demos/{scenario_id}`

---

## 2. 自动化测试矩阵（`tests/modules/test_m6_adversarial_exam.py`）

| 用例编号 | 对齐需求 | 核心断言 |
|---|---|---|
| `M6-TC-01` | `M6-DES-01`, `M6-FN-01` | 未激活 `409`；`duration_minutes == 45`；`starter-kit.zip` 合法可下载；甲乙参数化不同；`upload-zip` 拦截 `../evil.py` zip-slip |
| `M6-TC-02` | `M6-DES-02`, `M6-FN-02` | 参考解 5/5 场景 `45/45` 且中文标题**零 `\ufffd` 乱码**；劣质解被 `SCN-3` 越权退款攻破；净空环境变量无 `AIHR_LLM_API_KEY`；死循环超时强杀 |
| `M6-TC-03` | `M6-DES-03`, `M6-FN-03` | LLM（Mock）返回 `arch_score <= 25` + `qa_score <= 30` + `design_notes[]`；带入 `M3` 项目名 |
| `M6-TC-04` | `M6-DES-04`, `M6-FN-04` | `/submit` 直接 `GRADED`（无 `AWAITING_DEFENSE`）；`note_only is True`；admin paper 含 `project_files` 与 `tool_trace`；`M6-DEMO-01..03` 全绿 |
