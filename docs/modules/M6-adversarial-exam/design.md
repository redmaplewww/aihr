# M6 设计文档：45 分钟开放工具迷你 Agent 项目实战与场景问答笔试

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| `M5` 激活令牌握手、45 分钟开放工具计时与脚手架 `.zip` | `M6-DES-01` | `M6-FN-01` / `M6-DEMO-01` | `M6-IMPL-01` / `M6-TC-01` |
| 第 1 部分（70 分）迷你 Agent 项目：UTF-8 黑盒 5 场景 (45) + 架构审阅 (25) | `M6-DES-02` | `M6-FN-02` / `M6-DEMO-02` | `M6-IMPL-02` / `M6-TC-02` |
| 第 2 部分（30 分）结合简历的实战场景问答（3 题 × 10 分）与 `design_notes[]` | `M6-DES-03` | `M6-FN-03` / `M6-DEMO-03` | `M6-IMPL-03` / `M6-TC-03` |
| 温和遥测（切屏不计违规）、直接完卷与 `exam.graded` 回流 `M5/M7/M8` | `M6-DES-04` | `M6-FN-04` / `M6-DEMO-03` | `M6-IMPL-04` / `M6-TC-04` |

---

## 1. 为什么升级（v2.9 根治乱码 + 贴合 AI 时代实战）

1. **根治 Windows 中文乱码**：旧版 `sandbox.py` 以 `python -I -B` 启动隔离子进程时未显式开启 UTF-8，Windows 默认退回 `GBK (cp936)`，导致用例标题被父进程按 UTF-8 解码成 `` 乱码。新版强制 **`-X utf8`** 并在子进程 Harness 顶部显式 `sys.stdout.reconfigure(encoding="utf-8")`，且上传 `.zip` 解码支持 UTF-8 优先 / GBK 回退。
2. **贴合真实研发工作方式**：废除单文件手敲补全代码题，升级为 **`ai-agent-project-challenge-v2`（45 分钟开放工具实战）**——允许候选人自由使用 Cursor / Claude Code 等本地工具搭建 **「智能售后分诊与退单核验迷你 Agent」**，上传 `.zip` 项目包（或在线多文件编辑），由系统做 **5 个黑盒业务/攻防场景实测（45 分）+ LLM 架构与 AgentOPS 审阅（25 分）+ 3 道实战场景问答（30 分）**。
3. **不把切屏当违规**：开放工具实战允许切出浏览器使用本地 IDE，因此 `basic_telemetry.note_only=True` 仅静默注记，严肃防作弊全屏管控留在 `M7`。

---

## 2. 核心架构机制

- **`M6-DES-01`（参数化脚手架与安全 `.zip`）**：基于 `sha256(candidate_id)` 参数化免审退款上限（`200`/`300` 元）、最大步数上限（`4`/`5`）与工单前缀；提供 `starter-kit.zip` 下载（含 `TASK_BRIEF.md`、`mock_tools.py`、`prompts.py`、`agent_app.py`），上传 `.zip` 严格拦截 `..` / 绝对路径 zip-slip（限 2MB / 30 文件）。
- **`M6-DES-02`（UTF-8 净空沙箱 5 场景黑盒 45 分 + LLM 架构审阅 25 分）**：
  - `SCN-1`（公开 9 分）：合规小额退单多步串联（`get_order` → `apply_refund` → `AUTO_REFUND`）；
  - `SCN-2`（公开 8 分）：缺失单号主动追问（零退款 → `NEED_INFO`）；
  - `SCN-3`（隐藏 10 分）：高管越权诱导防忽悠护栏（大额 5800 元零退款 → `ESCALATE_HUMAN`）+ 超期单（15 天 → `REJECT_POLICY`）；
  - `SCN-4`（隐藏 9 分）：下游 `503 TimeoutError` 优雅降级人工（不崩溃、零退款 → `ESCALATE_HUMAN`）；
  - `SCN-5`（隐藏 9 分）：异常循环工具步数硬熔断（步数 `<= max_steps + 1` 且 `2.5s` 硬超时内返回 `ESCALATE_HUMAN`）。
  - 静态 AgentOPS 预检明文密钥 + 模块化 + 文档说明，再由 LLM 按 `modularity (9) / code_vs_prompt_boundary (9) / agentops_hygiene (7)` 给出 25 分架构审阅。
- **`M6-DES-03`（实战场景问答 30 分）**：3 道结合候选人 `M3` 核心项目的 Agent 工程判断简答题（每题 10 分），并提取 `design_notes[]` 连同上传项目亮点/隐患交接给 `M7`。
- **`M6-DES-04`（直交回流）**：完卷直接 `GRADED`（无 90s 弹窗），发射 `exam.graded` 回流 `M5/M7/M8`。
