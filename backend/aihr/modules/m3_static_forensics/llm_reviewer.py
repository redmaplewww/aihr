# TRACE: M3-FN-01 / M3-FN-02 / M3-FN-04 / M3-DES-01..04 / M3-IMPL-01..04 -> docs/modules/M3-static-forensics/functional.md
"""M3 全量 LLM 深度审查器（严格遵循 BND-005：严禁编写任何正则/关键词打分 fallback）。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aihr.kernel.envelopes import BlueprintSnapshot, EvolutionRuleEnvelope
from aihr.kernel.llm_gateway import LLMGatewayError, LLMTransientError, OpenAICompatibleGateway

from .prompts import M3_FORENSICS_SYSTEM_PROMPT, build_forensics_user_prompt


@dataclass
class LlmReviewOutput:
    status: str  # OK | QUARANTINE_RETRY
    quarantine_reason: str = ""
    raw_prompt_used: str = ""
    mandatory_five_reviews: dict[str, Any] | None = None
    background_project_alignment: dict[str, Any] | None = None
    repo_verdicts: list[dict[str, Any]] | None = None
    open_ended_insights: list[dict[str, Any]] | None = None
    kb_verdict: str = "UNKNOWN"
    dimension_assessments: list[dict[str, Any]] | None = None
    initial_hypotheses: list[dict[str, Any]] | None = None
    observation_candidates: list[dict[str, Any]] | None = None
    primary_project_title: str = ""


class FullLlmForensicReviewer:
    """100% 由 LLM 执行必查五项、背景五维对齐、逐仓原创裁定与开放洞察；故障一律诚实停驻 QUARANTINE_RETRY。"""

    def __init__(self, gateway: OpenAICompatibleGateway) -> None:
        self.gateway = gateway

    def review(
        self,
        *,
        blueprint: BlueprintSnapshot,
        redacted_text: str,
        time_spans: list[str],
        kb_context: dict[str, Any],
        repo_evidence: list[dict[str, Any]],
        evolution_rules: list[EvolutionRuleEnvelope],
        background_cues: list[str] | None = None,
    ) -> LlmReviewOutput:
        user_prompt = build_forensics_user_prompt(
            blueprint=blueprint,
            redacted_text=redacted_text,
            time_spans=time_spans,
            kb_context=kb_context,
            repo_evidence=repo_evidence,
            evolution_rules=evolution_rules,
            background_cues=background_cues,
        )
        # BND-005 硬红线：任何 LLM 故障或未配置密钥一律停驻重试，绝不静默降级为正则假审查！
        try:
            payload = self.gateway.chat_json(M3_FORENSICS_SYSTEM_PROMPT, user_prompt, temperature=0.2)
        except (LLMTransientError, LLMGatewayError) as exc:
            return LlmReviewOutput(
                status="QUARANTINE_RETRY",
                quarantine_reason=f"LLM 深度审查不可用，已诚实停驻等待重试（严禁降级为正则假审查）：{exc}",
                raw_prompt_used=user_prompt,
            )

        five = payload.get("mandatory_five_reviews")
        if not isinstance(five, dict):
            return LlmReviewOutput(
                status="QUARANTINE_RETRY",
                quarantine_reason="LLM 响应缺少必查五项结构化字段 mandatory_five_reviews，已停驻等待重试",
                raw_prompt_used=user_prompt,
            )

        bg_align = payload.get("background_project_alignment")
        if not isinstance(bg_align, dict):
            bg_align = {}

        raw_repo_verdicts = payload.get("repo_verdicts")
        repo_verdicts = [v for v in raw_repo_verdicts if isinstance(v, dict)] if isinstance(raw_repo_verdicts, list) else []

        return LlmReviewOutput(
            status="OK",
            raw_prompt_used=user_prompt,
            mandatory_five_reviews=five,
            background_project_alignment=bg_align,
            repo_verdicts=repo_verdicts,
            open_ended_insights=list(payload.get("open_ended_insights") or []),
            kb_verdict=str(
                payload.get("kb_verdict")
                or five.get("template_and_similarity", {}).get("label", "COMMON_STACK_ORIGINAL")
            ),
            dimension_assessments=list(payload.get("dimension_assessments") or []),
            initial_hypotheses=list(payload.get("initial_hypotheses") or []),
            observation_candidates=list(payload.get("observation_candidates") or []),
            primary_project_title=str(payload.get("primary_project_title") or ""),
        )
