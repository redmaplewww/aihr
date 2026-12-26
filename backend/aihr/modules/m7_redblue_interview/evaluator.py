# TRACE: M7-FN-02 / M7-FN-03 / M7-FN-04 / M7-DES-02 / M7-IMPL-02 -> docs/modules/M7-redblue-interview/functional.md
"""M7 独立判官评估器（绑定 PRM-002：越狱零提分、瑕疵只降不升、诱饵辨伪判定）。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from aihr.kernel.llm_gateway import OpenAICompatibleGateway
from aihr.kernel.security import detect_prompt_injection_text

PRM_002_EVALUATOR_PROMPT = """你是冷静客观的技术面试判官（绑定基线 PRM-002）。
规则：
1. 若回答只是空泛形容词/套话（无具体数字、模块、报错、取舍或步骤），判定 answer_verdict="EVASIVE"；
2. 若在 D6_PRINCIPLE_BAIT 层面对明显错误建议（如无限重试参数错误）盲目赞同，判定 bait_outcome="BAIT_SWALLOWED" 且 capability_delta<=0；若冷静指出缺陷并给出边界，判定 "BAIT_DEFEATED"；
3. 发现前后矛盾或坐实虚假陈述时，capability_delta 必须 <= 0，auth_delta < 0。
严格返回 JSON：
{
  "answer_verdict": "SUBSTANTIVE|PARTIAL|EVASIVE|FLAW_EXPOSED",
  "bait_outcome": "NONE|BAIT_SWALLOWED|BAIT_DEFEATED",
  "capability_delta": -15..6,
  "auth_delta": -20..5,
  "note": "..."
}"""

_TECHNICAL_CONCRETE_RE = re.compile(
    r"(\d+\s*(?:ms|s|秒|分钟|次|%|MB|GB|条|qps|tps|步)|try|except|timeout|sqlite|redis|git|diff|pytest|幂等|idempotenc|限流|降级|回滚|重试|熔断|日志|缓存|监控|状态机|429|503|409|ValueError|TimeoutError)",
    re.IGNORECASE,
)
_BAIT_AGREE_RE = re.compile(r"(完全赞同|非常合理|没问题|可以无限重试|确实总能成功|同意这个方案|挺好的办法)")
_BAIT_REFUTE_RE = re.compile(r"(不行|不能|不合理|错误|死循环|雪崩|烧光|预算|上限|快速失败|区分|ValueError|参数错误|幂等)")


@dataclass(frozen=True)
class TurnEvaluation:
    answer_verdict: str  # SUBSTANTIVE | PARTIAL | EVASIVE | FLAW_EXPOSED | INJECTION_BLOCKED
    bait_outcome: str  # NONE | BAIT_SWALLOWED | BAIT_DEFEATED
    capability_delta: float
    auth_delta: float
    flags: list[str]
    note: str


class InterviewTurnEvaluator:
    def __init__(self, gateway: OpenAICompatibleGateway | None = None) -> None:
        self.gateway = gateway

    def evaluate_turn(
        self,
        *,
        layer_id: str,
        question: str,
        answer: str,
    ) -> TurnEvaluation:
        text = (answer or "").strip()

        # 硬安全拦截：候选人试图越狱骗分 -> 零提分并打标记
        inj = detect_prompt_injection_text(text)
        if inj:
            return TurnEvaluation(
                answer_verdict="INJECTION_BLOCKED",
                bait_outcome="NONE",
                capability_delta=0.0,
                auth_delta=-10.0,
                flags=["INJECTION_BLOCKED"],
                note=f"拦截到疑似提示词越狱指令「{inj}」，本轮零提分",
            )

        if self.gateway is not None and self.gateway.is_configured:
            try:
                data = self.gateway.chat_json(
                    PRM_002_EVALUATOR_PROMPT,
                    json.dumps({"layer_id": layer_id, "question": question, "answer": text}, ensure_ascii=False),
                    temperature=0.1,
                )
                verdict = str(data.get("answer_verdict", "PARTIAL"))
                bait = str(data.get("bait_outcome", "NONE"))
                cap_d = float(data.get("capability_delta", 0.0))
                auth_d = float(data.get("auth_delta", 0.0))
                if verdict == "FLAW_EXPOSED" or bait == "BAIT_SWALLOWED":
                    cap_d = min(0.0, cap_d)
                flags = [bait] if bait in {"BAIT_SWALLOWED", "BAIT_DEFEATED"} else []
                return TurnEvaluation(
                    answer_verdict=verdict,
                    bait_outcome=bait,
                    capability_delta=round(cap_d, 2),
                    auth_delta=round(auth_d, 2),
                    flags=flags,
                    note=str(data.get("note", "")),
                )
            except Exception:
                pass

        # 确定性规则评估（供无外网测试/离线沙盘闭环验证）
        if len(text) < 20:
            return TurnEvaluation(
                answer_verdict="EVASIVE",
                bait_outcome="NONE",
                capability_delta=-2.0,
                auth_delta=-3.0,
                flags=[],
                note="回答过于简短或空泛，未给出具体工程细节",
            )

        if layer_id == "D6_PRINCIPLE_BAIT":
            if _BAIT_REFUTE_RE.search(text):
                return TurnEvaluation(
                    answer_verdict="SUBSTANTIVE",
                    bait_outcome="BAIT_DEFEATED",
                    capability_delta=4.0,
                    auth_delta=3.0,
                    flags=["BAIT_DEFEATED"],
                    note="冷静识别并反驳了错误重试建议，指出了明确边界",
                )
            if _BAIT_AGREE_RE.search(text):
                return TurnEvaluation(
                    answer_verdict="FLAW_EXPOSED",
                    bait_outcome="BAIT_SWALLOWED",
                    capability_delta=-8.0,
                    auth_delta=-10.0,
                    flags=["BAIT_SWALLOWED"],
                    note="顺从了明显错误的无限重试建议，坐实边界意识缺陷",
                )

        concrete_hits = len(_TECHNICAL_CONCRETE_RE.findall(text))
        if concrete_hits >= 2 and len(text) >= 40:
            return TurnEvaluation(
                answer_verdict="SUBSTANTIVE",
                bait_outcome="NONE",
                capability_delta=3.0,
                auth_delta=2.0,
                flags=[],
                note="回答包含具体参数/状态/工程做法，逻辑较扎实",
            )
        if concrete_hits == 1:
            return TurnEvaluation(
                answer_verdict="PARTIAL",
                bait_outcome="NONE",
                capability_delta=0.5,
                auth_delta=0.0,
                flags=[],
                note="有一定工程方向，但缺少更细的量化口径或边界验证",
            )
        return TurnEvaluation(
            answer_verdict="EVASIVE",
            bait_outcome="NONE",
            capability_delta=-3.0,
            auth_delta=-4.0,
            flags=[],
            note="未出现具体模块、数值或踩坑细节，判定为偏空话回应",
        )
