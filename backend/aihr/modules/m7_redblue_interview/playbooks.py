# TRACE: M7-FN-02 / M7-FN-03 / M7-DES-02 / M7-DES-03 / M7-IMPL-03 -> docs/modules/M7-redblue-interview/functional.md
"""M7 五维全息人物侧写与自由追击策略定义：ai-agent-holistic-freeflow-v2（零固定流程、零伪代码）。"""

from __future__ import annotations

from typing import Any

PLAYBOOK_ID = "ai-agent-holistic-freeflow-v2"

FIVE_PORTRAIT_FACETS: list[dict[str, str]] = [
    {
        "facet_id": "F1_DESIGN_AND_FUNDAMENTALS",
        "short_label": "设计底蕴",
        "title": "工程设计与底层底蕴",
        "goal": "看懂模块拆解、数据流与方案取舍，并在候选人提到具体技术时随境穿插 1～2 次适度底层原理快检。",
    },
    {
        "facet_id": "F2_AUTHENTICITY_AND_HONESTY",
        "short_label": "真实诚实",
        "title": "真实度与认知诚实度",
        "goal": "结合上游证据核实亲历贡献，并在触及知识盲区时分辨坦诚推演与不懂装懂硬编。",
    },
    {
        "facet_id": "F3_DEV_AND_AI_HABITS",
        "short_label": "开发习惯",
        "title": "开发与 AI 协作习惯",
        "goal": "摸清日常排障步骤、测试习惯、如何给 AI 喂上下文、以及防 AI 幻觉埋雷的工程纪律。",
    },
    {
        "facet_id": "F4_LEARNING_AND_CURIOSITY",
        "short_label": "自学好奇",
        "title": "自学路径与内驱好奇心",
        "goal": "了解面对陌生技术栈的上手方式，以及非任务强派的主动折腾与复盘经历。",
    },
    {
        "facet_id": "F5_PERSONALITY_AND_COLLAB",
        "short_label": "性格协作",
        "title": "性格归因与协作抗压",
        "goal": "观察面对质疑或糟糕架构提议时的沟通姿态（防御甩锅 / 盲从 / 守底线沟通）与失误归因方式（内/外归因）。",
    },
]

TACTICAL_INTENTS: tuple[str, ...] = (
    "设计取舍深挖",
    "随境原理八股",
    "证据施压与拷打",
    "开发与AI习惯侧写",
    "自学与内驱探索",
    "性格与归因观察",
    "架构定力辨伪",
)

DEFAULT_FLAWED_PROPOSAL = (
    "如果为了省一半代码量，干脆把中间状态表去掉，把历史上下文全塞进多轮 Prompt 让大模型自己记状态，报错了就统一无限重试，你会同意这么改吗？"
)


def list_playbooks() -> list[dict[str, Any]]:
    return [
        {
            "playbook_id": PLAYBOOK_ID,
            "title": "AI Agent 工程师 · 五维全息人物侧写自由追问",
            "camera_required": False,
            "fixed_flow": False,
            "pseudocode_required": False,
            "max_contextual_fundamentals": 2,
            "facet_count": len(FIVE_PORTRAIT_FACETS),
            "facets": FIVE_PORTRAIT_FACETS,
            "intents": list(TACTICAL_INTENTS),
        }
    ]
