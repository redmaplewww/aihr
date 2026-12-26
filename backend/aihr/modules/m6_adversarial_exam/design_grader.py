# TRACE: M6-FN-03 / M6-DES-03 / M6-IMPL-03 -> docs/modules/M6-adversarial-exam/functional.md
"""M6 第 2 题轻量工程短设计评分器（LLM 透明量表 40 分 + 提取 design_notes[] 交接给 M7）。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from aihr.kernel.llm_gateway import LLMGatewayError, LLMTransientError, OpenAICompatibleGateway

_GRADER_SYSTEM_PROMPT = """你是友好、客观的技术面试笔试阅卷老师。
请按以下透明量表给候选人 3 个工程短设计回答打分（满分 40 分：Q1<=14, Q2<=14, Q3<=12）：
- 具体可执行（50%）：明确状态、参数或具体步骤，而非空喊口号
- 前后逻辑自洽（30%）：方案与代价权衡清楚
- 贴合真实场景（20%）：面向真实用户故障而非背诵八股
并提取 2~3 条温和的核心设计要点放入 design_notes[] 供后续面试官自然展开深聊。
严格返回 JSON：
{
  "total_score": 0-40,
  "breakdown": {"Q1": 0-14, "Q2": 0-14, "Q3": 0-12},
  "design_notes": ["..."],
  "feedback": "..."
}"""


@dataclass
class DesignGradeResult:
    status: str  # OK | PENDING_LLM
    score: float
    breakdown: dict[str, float]
    design_notes: list[str]
    feedback: str


class ShortDesignGrader:
    def __init__(self, gateway: OpenAICompatibleGateway | None) -> None:
        self.gateway = gateway

    def grade(self, questions: list[dict[str, Any]], answers: dict[str, str]) -> DesignGradeResult:
        non_empty = {k: (v or "").strip() for k, v in answers.items() if (v or "").strip()}
        if not non_empty:
            return DesignGradeResult(
                status="OK",
                score=0.0,
                breakdown={"Q1": 0.0, "Q2": 0.0, "Q3": 0.0},
                design_notes=[],
                feedback="未填写第 2 题工程短设计",
            )
        if self.gateway is None or not self.gateway.is_configured:
            # 未配置 LLM 时诚实停驻待阅卷（不乱给 0 分）
            notes = [f"{k}：{v[:80]}" for k, v in list(non_empty.items())[:3]]
            return DesignGradeResult(
                status="PENDING_LLM",
                score=0.0,
                breakdown={"Q1": 0.0, "Q2": 0.0, "Q3": 0.0},
                design_notes=notes,
                feedback="大模型阅卷密钥尚未配置，已保留原始回答与笔记待复核",
            )

        user_payload = json.dumps({"questions": questions, "answers": non_empty}, ensure_ascii=False, indent=2)
        try:
            data = self.gateway.chat_json(_GRADER_SYSTEM_PROMPT, user_payload, temperature=0.1)
        except (LLMTransientError, LLMGatewayError) as exc:
            notes = [f"{k}：{v[:80]}" for k, v in list(non_empty.items())[:3]]
            return DesignGradeResult(
                status="PENDING_LLM",
                score=0.0,
                breakdown={"Q1": 0.0, "Q2": 0.0, "Q3": 0.0},
                design_notes=notes,
                feedback=f"模型阅卷暂不可用，已停驻待重试：{exc}",
            )

        raw_bd = data.get("breakdown") or {}
        q1 = max(0.0, min(14.0, float(raw_bd.get("Q1", 0.0))))
        q2 = max(0.0, min(14.0, float(raw_bd.get("Q2", 0.0))))
        q3 = max(0.0, min(12.0, float(raw_bd.get("Q3", 0.0))))
        total = round(min(40.0, q1 + q2 + q3), 2)
        return DesignGradeResult(
            status="OK",
            score=total,
            breakdown={"Q1": q1, "Q2": q2, "Q3": q3},
            design_notes=[str(n) for n in (data.get("design_notes") or [])][:4],
            feedback=str(data.get("feedback") or ""),
        )
