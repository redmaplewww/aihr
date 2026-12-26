# TRACE: M6-FN-01 / M6-DES-01 / M6-IMPL-01 / M6-DEMO-01 -> docs/modules/M6-adversarial-exam/functional.md
"""M6 18 分钟轻量实战题包：ai-agent-lightweight-v1（无 90s 交卷弹窗 Diff 追问）。"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

STARTER_CODE_TEMPLATE = """from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


class TransientToolError(RuntimeError):
    \"\"\"临时网络抖动或 503 限流，允许有限重试。\"\"\"


@dataclass
class ToolRequest:
    tool_name: str
    payload: dict[str, Any]
    idempotency_key: str


class AgentToolRunner:
    def __init__(self, max_retries: int = __MAX_RETRIES__) -> None:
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
"""

REFERENCE_SOLUTION_CODE = """from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


class TransientToolError(RuntimeError):
    \"\"\"临时网络抖动或 503 限流，允许有限重试。\"\"\"


@dataclass
class ToolRequest:
    tool_name: str
    payload: dict[str, Any]
    idempotency_key: str


class AgentToolRunner:
    def __init__(self, max_retries: int = __MAX_RETRIES__) -> None:
        self.max_retries = max_retries
        self._cache: dict[str, dict[str, Any]] = {}

    def execute(
        self,
        req: ToolRequest,
        invoke: Callable[[str, dict[str, Any]], Any],
    ) -> dict[str, Any]:
        if req.idempotency_key in self._cache:
            cached = dict(self._cache[req.idempotency_key])
            cached["cached"] = True
            return cached

        attempts = 0
        last_error = ""
        max_attempts = 1 + max(0, int(self.max_retries))

        while attempts < max_attempts:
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
                if attempts >= max_attempts:
                    break
                continue
            except ValueError as exc:
                return {
                    "status": "error",
                    "error": str(exc),
                    "attempts": attempts,
                    "cached": False,
                }
            except TimeoutError as exc:
                return {
                    "status": "error",
                    "error": str(exc),
                    "attempts": attempts,
                    "cached": False,
                }

        return {
            "status": "error",
            "error": last_error or "transient_exhausted",
            "attempts": attempts,
            "cached": False,
        }
"""


@dataclass(frozen=True)
class ExamVariant:
    cartridge_id: str
    duration_minutes: int
    max_retries: int
    timeout_ms: int
    idempotency_prefix: str
    starter_code: str
    part2_questions: list[dict[str, Any]]


def list_cartridges() -> list[dict[str, Any]]:
    return [
        {
            "cartridge_id": "ai-agent-lightweight-v1",
            "title": "AI Agent 工程师 · 18 分钟轻量实战卷",
            "duration_minutes": 18,
            "part1_title": "修复 Agent 工具调用执行器 agent_tool_runner.py（60 分 · 10 分钟）",
            "part2_title": "结合本人项目的轻量工程短设计（40 分 · 8 分钟）",
            "has_90s_diff_popup": False,
        }
    ]


def build_variant_for_candidate(candidate_id: str, project_title: str = "") -> ExamVariant:
    """基于 sha256(candidate_id) 轻量参数化，防整段复制网络答案。"""
    digest = hashlib.sha256(candidate_id.encode("utf-8")).digest()
    max_retries = 2 if (digest[0] % 2 == 0) else 3
    timeout_ms = 1200 + (digest[1] % 4) * 200
    prefix = f"req_{digest.hex()[:6]}"
    proj = project_title.strip() or "你最熟悉的一个 AI Agent/后端项目"

    questions = [
        {
            "qid": "Q1",
            "title": "失败兜底与降级（14 分）",
            "max_score": 14,
            "prompt": f"在「{proj}」里，如果你依赖的外部大模型接口突然超时或连续报 503，你会怎么处理当前用户请求和已产生的中间状态？写清楚 2～3 步具体动作即可。",
        },
        {
            "qid": "Q2",
            "title": "防死循环与控成本（14 分）",
            "max_score": 14,
            "prompt": "如果你的 Agent 允许自动调用多个工具，上线后怎么防止它陷入“反复调工具烧光预算”？请给出至少 2 个具体的限制参数或判断条件。",
        },
        {
            "qid": "Q3",
            "title": "上线前最小验收（12 分）",
            "max_score": 12,
            "prompt": "假设明天要给第一批真实用户试用，你最先会测哪 2 个最容易出问题的场景，怎么判断算“能上线”？",
        },
    ]

    starter = STARTER_CODE_TEMPLATE.replace("__MAX_RETRIES__", str(max_retries))
    return ExamVariant(
        cartridge_id="ai-agent-lightweight-v1",
        duration_minutes=18,
        max_retries=max_retries,
        timeout_ms=timeout_ms,
        idempotency_prefix=prefix,
        starter_code=starter,
        part2_questions=questions,
    )
