# TRACE: M10-FN-02 / M10-DES-02 / M10-IMPL-02 / M10-DEMO-01 -> docs/modules/M10-evolution-observer/functional.md
"""M10 批量经验归纳提案器（LLM 驱动；样本不足不凑假提案，LLM 故障诚实上抛）。"""

from __future__ import annotations

import json
import uuid
from typing import Any

from aihr.kernel.llm_gateway import LLMTransientError, OpenAICompatibleGateway

from .store import EvolutionStore

_SYNTH_PROMPT = """你是招聘评审经验归纳专家。
请阅读近期收集的筛查线索、分差背离样本和人工纠偏记录，归纳 1~2 条可操作、克制防误杀的新审查经验规则草案。
严格返回 JSON：
{
  "proposals": [
    {
      "title": "...",
      "target_stage": "M3_REVIEW_APPENDIX|M4_WEIGHT_HINT|M7_PROBE_FOCUS",
      "judgment_guide": "...",
      "positive_examples": ["..."],
      "negative_examples": ["..."],
      "match_keywords": ["..."]
    }
  ]
}"""


def synthesize_rule_proposals(
    *,
    store: EvolutionStore,
    gateway: OpenAICompatibleGateway | None,
    job_slug: str | None = None,
    min_samples: int = 3,
) -> list[dict[str, Any]]:
    target_job = job_slug or "ai-agent-engineer"
    obs = store.list_observations(job_slug=target_job, limit=50)
    if len(obs) < min_samples:
        return []
    if gateway is None or not gateway.is_configured:
        raise LLMTransientError("大模型 API Key 或模型名尚未配置，无法执行经验归纳合成（拒绝造假提案）")

    payload = json.dumps({"job_slug": target_job, "observations": obs}, ensure_ascii=False, indent=2)
    data = gateway.chat_json(_SYNTH_PROMPT, payload, temperature=0.2)
    raw_list = list(data.get("proposals") or [])
    created: list[dict[str, Any]] = []
    for item in raw_list:
        pid = f"prp_{uuid.uuid4().hex[:10]}"
        saved = store.save_proposal(
            proposal_id=pid,
            job_slug=target_job,
            target_stage=str(item.get("target_stage") or "M3_REVIEW_APPENDIX"),
            title=str(item.get("title") or "新观察经验规则"),
            judgment_guide=str(item.get("judgment_guide") or ""),
            examples={
                "positive_examples": list(item.get("positive_examples") or []),
                "negative_examples": list(item.get("negative_examples") or []),
                "match_keywords": list(item.get("match_keywords") or []),
            },
            status="PENDING_BACKTEST",
        )
        created.append(saved)
    return created
