# M6 首套完整试卷方案：`ai-agent-lightweight-v1`（AI Agent 工程师 · 18 分钟轻量实战卷）

- **适用岗位**：`ai-agent-engineer`（AI Agent 研发工程师）
- **总时长与分值**：**18 分钟 · 满分 100 分 · 建议及格线 60 分**（无 90s 交卷弹窗追问）
- **命题原则**：考真实日常开发里一定会撞上的工程基本功（**工具调用容错 + 防重复执行 + 成本/边界设计**），题干友好清晰，不玩文字游戏、不设羞辱暗桩。

---

## 试卷结构一览

| 部分 | 建议时长 | 分值 | 形式 | 核心考察能力 |
|---|---|---|---|---|
| **第 1 题**：修好一个不太可靠的 Agent 工具执行器 | 10 分钟 | **60 分** | 单文件 Python 代码修复（约 70 行，3 处明确真实缺陷） | 超时/异常处理、有界重试、幂等防重复写入 |
| **第 2 题**：结合你的项目聊聊线上容错设计 | 8 分钟 | **40 分** | 3 个简洁文字短问（每问 80～200 字，自动带入候选人简历项目名） | 故障降级、成本/死循环护栏、上线前验收思路 |

---

## 第 1 题（60 分 · 建议 10 分钟）：修复 Agent 工具调用执行器 `agent_tool_runner.py`

### 给候选人看的题目背景（纯友好业务语言）
我们在开发一个会自动帮用户调用外部工具（例如“创建工单”、“发通知”）的 AI Agent。下面这段 `agent_tool_runner.py` 在跑通简单演示后，上线前发现有 **3 个实际问题**：
1. **偶发故障未受控重试**：外部工具临时报错（抛 `TransientToolError`）时，系统没有做合理重试，或者重试次数没封顶。希望最多执行 `1 + max_retries` 次（默认参数由系统按考生微调为 `2` 或 `3`）；如果遇到明确参数错误（`ValueError`），**不要重试**，直接报错返回。
2. **成功结果重复执行（缺幂等保护）**：当同一笔带相同 `idempotency_key` 的请求因为网络抖动被调用两次时，系统真的调用了两次外部工具（例如发了两封一样的邮件）。希望**成功执行过一次的 `idempotency_key` 直接返回上次缓存的结果**，不要重复调用外部工具；但**如果上次执行失败了，允许下次重试**。
3. **超时/异常被悄悄吞掉**：当外部工具执行抛出未预期异常或超时（`TimeoutError`）时，返回值误把状态标记成了 `"ok"`，导致上层 Agent 以为成功了。希望正确返回 `{"status": "error", "error": "...", "attempts": n, "cached": False}`。

### 候选人看到的起始代码 `agent_tool_runner.py`（含 3 处清晰缺陷）
```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


class TransientToolError(RuntimeError):
    """临时网络抖动或 503 限流，允许有限重试。"""


@dataclass
class ToolRequest:
    tool_name: str
    payload: dict[str, Any]
    idempotency_key: str


class AgentToolRunner:
    def __init__(self, max_retries: int = __MAX_RETRIES__) -> None:
        # 轻量参数化占位：不同考生可能为 2 或 3
        self.max_retries = max_retries
        self._cache: dict[str, dict[str, Any]] = {}

    def execute(
        self,
        req: ToolRequest,
        invoke: Callable[[str, dict[str, Any]], Any],
    ) -> dict[str, Any]:
        # 缺陷 A：未检查已成功的 idempotency_key 缓存，重复请求会反复调用外部工具
        attempts = 0
        last_error: str = ""

        # 缺陷 B：遇到 TransientToolError 没有正确按 1 + max_retries 有界重试；
        #         遇到 ValueError 也应该立刻停止，不该重试
        while True:
            attempts += 1
            try:
                result = invoke(req.tool_name, req.payload)
                response = {
                    "status": "ok",
                    "result": result,
                    "attempts": attempts,
                    "cached": False,
                }
                self._cache[req.idempotency_key] = response
                return response
            except TransientToolError as exc:
                last_error = str(exc)
                # Bug：忘记判断 attempts >= 1 + self.max_retries 导致无限重试
                continue
            except ValueError as exc:
                last_error = str(exc)
                # Bug：明确参数错误不应该继续重试（应立即返回 error）
                if attempts >= 2:
                    return {
                        "status": "error",
                        "error": last_error,
                        "attempts": attempts,
                        "cached": False,
                    }
                continue
            except TimeoutError as exc:
                # 缺陷 C：异常被误标为 "ok" 并写进缓存，导致后续请求以为已成功
                response = {
                    "status": "ok",
                    "result": None,
                    "error": str(exc),
                    "attempts": attempts,
                    "cached": False,
                }
                self._cache[req.idempotency_key] = response
                return response

        return {
            "status": "error",
            "error": last_error or "transient_exhausted",
            "attempts": attempts,
            "cached": False,
        }
```

### 第 1 题透明判分标准（2 条公开自测 + 4 条隐藏单测，合计 60 分）

| 用例类型 | 编号 | 测试场景 | 关键断言 | 分值 |
|---|---|---|---|---|
| 公开自测 | `PUB-1` | 正常首次调用 | 返回 `status=="ok"`, `attempts==1`, `cached==False` | 10 分 |
| 公开自测 | `PUB-2` | 临时故障 1 次后成功 | `TransientToolError` 1 次后第 2 次成功，`attempts==2`, `status=="ok"` | 10 分 |
| 隐藏单测 | `HID-1` | 同 `idempotency_key` 重复提交 | 仅真实调用 `invoke` 1 次；第 2 次返回 `cached==True` 且结果一致 | 12 分 |
| 隐藏单测 | `HID-2` | 临时故障持续超过上限 | 调用总次数精确等于 `1 + max_retries`，返回 `status=="error"` | 10 分 |
| 隐藏单测 | `HID-3` | 参数错误 `ValueError` | **不重试**（`attempts==1`），返回 `status=="error"` 且不缓存 | 8 分 |
| 隐藏单测 | `HID-4` | 工具超时 `TimeoutError` | 返回 `status=="error"` 且**不写入成功缓存**，下次同键调用仍会真实执行 | 10 分 |

*(说明：公开自测仅验证基本通路与 1 次重试，隐藏单测与题干 3 条要求 100% 透明对齐，无阴险暗桩。)*

---

## 第 2 题（40 分 · 建议 8 分钟）：结合本人项目的轻量工程短设计

系统自动从 `M3 ForensicLedgerEnvelope` 中取出候选人简历里最有代表性的项目名称填入 `{project_title}`（若无则回退为“你最熟悉的一个 AI Agent/后端项目”）：

1. **短问 1 · 失败兜底与降级（14 分）**
   > 在「`{project_title}`」里，如果你依赖的外部大模型接口突然超时或连续报 503，你会怎么处理当前用户请求和已产生的中间状态？写清楚 2～3 步具体动作即可。
2. **短问 2 · 防死循环与控成本（14 分）**
   > 如果你的 Agent 允许自动调用多个工具，上线后怎么防止它陷入“反复调工具烧光预算”？请给出至少 2 个具体的限制参数或判断条件。
3. **短问 3 · 上线前最小验收（12 分）**
   > 假设明天要给第一批真实用户试用，你最先会测哪 2 个最容易出问题的场景，怎么判断算“能上线”？

### 第 2 题 LLM 评分量表（满分 40 分）
- **具体可执行（50%）**：写出明确状态、参数或具体处理顺序（如“停在待重试态不标 0 分”、“最大步数 6 步 + 单次 15s 超时 + 预算上限”），而不是空喊“做好监控与重试”。
- **前后逻辑自洽（30%）**：方案不会自相矛盾，能说明为什么这么选、代价是什么。
- **贴合真实场景（20%）**：围绕真实用户痛点而非背诵八股概念。
- **输出交接给 `M7`**：系统从三段回答中温和提取 2～3 条核心工程观点存入 `design_notes[]`，供 `M7` 面试自然展开深聊。

---

## 温和基础防作弊边界说明

- **轻量参数化**：每个候选人收到的 `max_retries`（2 或 3）与 `idempotency_prefix` 由 `sha256(candidate_id)` 生成，防止直接复制整段网上答案。
- **静默遥测（仅注记，不吓人、不自动淘汰）**：后台悄悄记录切屏次数 `blur_count`、单次最大粘贴字数 `max_paste_chars` 与公开测试运行次数 `smoke_runs`（`note_only=True`），仅在 `M7/M8` 中作为温和参考信息，绝不弹窗警告或直接判 0 分。
- **安全沙箱**：第 1 题代码在白名单净空环境变量的 `python -I -B` 临时子进程内限时运行（单测硬超时 2s），彻底隔离宿主机密钥与文件。
