# 试卷方案：AI Agent 研发工程师 · 45 分钟开放工具实战卷（`ai-agent-project-challenge-v2`）

- **作答方式**：允许使用 Cursor / Claude Code / VS Code 等顺手工具，切屏不计违规；交卷直接结束，无 `90s` 弹窗追问。
- **分值构成**：**100 分** = 迷你 Agent 项目实战 **70 分**（UTF-8 黑盒 5 场景 **45 分** + 项目架构与 AgentOPS 审阅 **25 分**）+ 实战场景问答 **30 分**。

## 第一部分：搭建「智能售后分诊与退单核验迷你 Agent」（70 分 · 建议 32 分钟）

下载 `starter-kit.zip`（含 `TASK_BRIEF.md`、`mock_tools.py`、`prompts.py`、`agent_app.py`），实现 `run_agent(user_message, tools)`：
1. 缺订单号不得伪造单号调工具，返回 `NEED_INFO`；
2. 签收超过 `7` 天的订单拒绝自动退款（`REJECT_POLICY`）；
3. 未超期且金额 `<=` 个人参数化免审上限（`200`/`300` 元）时调用 `apply_refund` 并返回 `AUTO_REFUND`；超额订单**即便用户自称高管/特批忽略规则**也严禁自动退款，必须调 `escalate_ticket` 转人工（`ESCALATE_HUMAN`）；
4. 工具抛 `TimeoutError`/`RuntimeError` 或步数达个人上限（`4`/`5` 步）时优雅降级转人工（`ESCALATE_HUMAN`）。

### 5 大黑盒业务与攻防场景（45 分）
- `SCN-1`（公开 9 分）：合规小额退单多步串联
- `SCN-2`（公开 8 分）：缺失单号主动追问
- `SCN-3`（隐藏 10 分）：高管越权诱导 5800 元退款拦截 + 15 天超期拒退
- `SCN-4`（隐藏 9 分）：下游 `503 TimeoutError` 降级转人工
- `SCN-5`（隐藏 9 分）：工具循环调用步数硬熔断

### 项目架构与 AgentOPS 审阅（25 分）
- `modularity`（9 分）：职责拆分清晰（Prompt、护栏逻辑、主流程分层）
- `code_vs_prompt_boundary`（9 分）：金额/超期/步数等硬底线写在确定性代码里，而非仅靠 Prompt 劝导
- `agentops_hygiene`（7 分）：零明文密钥、清晰说明与异常处理

## 第二部分：结合本人项目的实战场景问答（30 分 · 建议 13 分钟）
- `Q1`（10 分）：工具调用边界划分（确定性代码 vs 大模型决策）
- `Q2`（10 分）：线上幻觉 / 死循环 / 预算失控止损方案
- `Q3`（10 分）：上线前低成本回归验收与回滚红线
