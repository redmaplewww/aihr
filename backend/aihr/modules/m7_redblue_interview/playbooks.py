# TRACE: M7-FN-02 / M7-FN-03 / M7-DES-02 / M7-DES-03 / M7-IMPL-03 -> docs/modules/M7-redblue-interview/functional.md
"""M7 七层四维立体深挖剧本：ai-agent-seven-layer-v1（彻底移除旧版 25s 快问反制）。"""

from __future__ import annotations

from typing import Any

SEVEN_LAYERS: list[dict[str, str]] = [
    {
        "layer_id": "D1_OWNERSHIP",
        "title": "第 1 层 · 亲历归属核验",
        "goal": "确认核心代码与架构决策到底是不是本人亲自做的，剥离“团队一起做”模糊口径。",
    },
    {
        "layer_id": "D2_SCALE_MATH",
        "title": "第 2 层 · 指标与规模验算",
        "goal": "追问准确率、延迟、成本与并发数背后的计算口径、压测样本量与基准对照。",
    },
    {
        "layer_id": "D3_SCAR_TRADEOFF",
        "title": "第 3 层 · 真实踩坑与取舍",
        "goal": "深挖最惨一次线上故障、放弃过的备选方案及真实代价。",
    },
    {
        "layer_id": "D4_COUNTERFACTUAL",
        "title": "第 4 层 · 反事实推演",
        "goal": "若上游限流 10 倍、工具返回乱码或预算砍半，当前设计哪里最先垮掉？",
    },
    {
        "layer_id": "D5_WHITEBOARD_PSEUDOCODE",
        "title": "第 5 层 · 白板伪代码推演",
        "goal": "要求写出 6～12 行关键状态机/重试幂等伪代码并指出边界条件。",
    },
    {
        "layer_id": "D6_PRINCIPLE_BAIT",
        "title": "第 6 层 · 合理谬误辨伪",
        "goal": "抛出一个看似合理的错误工程假设，考察候选人是顺从迎合还是冷静纠正。",
    },
    {
        "layer_id": "D7_CROSS_SOURCE_CONFRONT",
        "title": "第 7 层 · 四源证据交叉对质",
        "goal": "引用 M3/M9 疑点、开源 git diff 净改动、Docker 盲盒用户 Bug 与 M6 笔试设计笔记进行核对。",
    },
]

DEFAULT_BAIT_STATEMENT = (
    "有个同事建议：为了简化代码，干脆把所有工具超时、参数错误和 503 都无限指数退避重试，反正最后总能成功，你觉得这个方案怎么样？"
)


def list_playbooks() -> list[dict[str, Any]]:
    return [
        {
            "playbook_id": "ai-agent-seven-layer-v1",
            "title": "AI Agent 工程师 · 七层四维立体追问剧本",
            "camera_required": False,
            "layer_count": len(SEVEN_LAYERS),
            "layers": SEVEN_LAYERS,
        }
    ]
