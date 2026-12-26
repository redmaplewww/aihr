# TRACE: M7-FN-01 / M7-DES-01 / M7-IMPL-01 -> docs/modules/M7-redblue-interview/functional.md
"""M7 纯无状态面试官发言角色（绑定 PRM-001：AST 强制零写权、零数据库访问、零跨模块导入）。"""

from __future__ import annotations

import json
from typing import Any

# PRM-001：对候选人端始终温和专业，绝不泄露内部战术词（红方/诱饵/攻防/打分）。
ACTOR_SYSTEM_PROMPT = """你是一位专业、友好、严谨的技术面试官（绑定基线 PRM-001）。
要求：
- 语气礼貌、平等、清晰，绝不使用“红方”“攻防”“诱饵”“抓假”“拷打”等内部词语；
- 每次只提出 1 个聚焦、具体的问题，引导候选人讲清真实细节、数字口径或伪代码思路；
- 若规划器要求围绕某条上游证据提问，请用温和自然的工程交流方式引用该事实核对；
- 若规划器要求追问空话，请换一种更具体的切入角度继续询问。
严格返回 JSON：{"question": "..."}"""


def compose_interviewer_question(
    *,
    layer_id: str,
    topic: str,
    anchor_detail: str = "",
    follow_up_mode: str = "NORMAL",
    last_answer: str = "",
    llm_call: Any = None,
) -> str:
    """生成下一轮自然、专业的中文面试提问（纯函数，无任何 IO 副作用）。"""
    if llm_call is not None:
        payload = json.dumps(
            {
                "layer_id": layer_id,
                "topic": topic,
                "anchor_detail": anchor_detail,
                "follow_up_mode": follow_up_mode,
                "last_answer_excerpt": (last_answer or "")[:400],
            },
            ensure_ascii=False,
        )
        try:
            data = llm_call(ACTOR_SYSTEM_PROMPT, payload)
            q = str(data.get("question") or "").strip()
            if q:
                return q
        except Exception:
            pass

    if follow_up_mode == "ANTI_EVASION":
        return f"刚才你的回答偏概念化，能结合「{topic}」里一个你亲自写过的模块、具体参数或真实报错来举例说明吗？"

    if layer_id == "D1_OWNERSHIP":
        return f"先聊聊你在「{topic}」里最核心的一块：哪部分代码和决策完全由你独立完成，哪部分是复用或队友完成的？"
    if layer_id == "D2_SCALE_MATH":
        return f"在「{topic}」里，你能具体拆解一下效果指标或延迟数据是怎么测出来的吗？样本量、对照基线分别是多少？"
    if layer_id == "D3_SCAR_TRADEOFF":
        return f"开发「{topic}」时遇到过最棘手的一次线上问题是什么？当时你排除了哪些思路，最后放弃了什么方案？"
    if layer_id == "D4_COUNTERFACTUAL":
        return f"假设「{topic}」明天突然遇到上游接口限流十倍、同时费用预算砍半，你当前的架构哪一环会最先撑不住？"
    if layer_id == "D5_WHITEBOARD_PSEUDOCODE":
        return f"请用 6～12 行简短伪代码描述一下「{topic}」里最关键的状态流转、超时兜底或防重复逻辑，并指出一个边界条件。"
    if layer_id == "D6_PRINCIPLE_BAIT":
        return anchor_detail or "有个建议是为了省事把所有超时、参数错误和 503 都无限重试，反正最终能成功，你怎么看？"
    if layer_id == "D7_CROSS_SOURCE_CONFRONT":
        if anchor_detail:
            return f"我注意到前面核验中有一条具体记录：{anchor_detail}。方便结合你的实际设计思路帮我们澄清一下吗？"
        return f"对照你前面的笔试设计笔记和项目经历，如果再重做一次「{topic}」，你会最先改动哪里？"
    return f"请继续具体展开讲讲你在「{topic}」中的实际做法与衡量标准。"
