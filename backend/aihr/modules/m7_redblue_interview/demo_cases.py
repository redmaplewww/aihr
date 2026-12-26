# TRACE: M7-DEMO-01 / M7-DEMO-02 / M7-DEMO-03 -> docs/modules/M7-redblue-interview/functional.md
"""M7 四格沙盘可回放演示剧本（五维全息自由追问与人物侧写版）。"""

from __future__ import annotations

from aihr.kernel.envelopes import (
    AntiCheatEvent,
    DemoRunResult,
    HandoffEventRecord,
    HandoffEventType,
    InterviewFocusPolicy,
    WorkflowStepTrace,
)

from .anti_cheat import evaluate_focus_violation
from .kiosk_protocol import BrowserOnlyBoundaryInfo
from .playbooks import FIVE_PORTRAIT_FACETS, TACTICAL_INTENTS
from .service import InterviewService

M7_DEMO_CATALOG: list[dict[str, str]] = [
    {
        "scenario_id": "M7-DEMO-01",
        "title": "五维全息自由追问与随境八股克制护栏",
        "summary": "展示不锁流程、零写伪代码的自由侦探式面谈，随境穿插适度原理八股（<=2 次且不连续），摸清 5 个切面后自主收官。",
    },
    {
        "scenario_id": "M7-DEMO-02",
        "title": "四源底案施压与习惯/性格侧写",
        "summary": "演示将 M3/M9 疑点、开源 git diff、Docker 盲测 Bug 与 M6 笔试痕迹自然融入对话，观察盲区诚实度、归因方式与架构定力。",
    },
    {
        "scenario_id": "M7-DEMO-03",
        "title": "三位一体防作弊护栏与边界声明",
        "summary": "演示禁复制水印、输入法/分屏检测、全屏防切屏升级为 WARN/CRITICAL，诚实声明纯浏览器边界。",
    },
]


def run_m7_demo(scenario_id: str, service: InterviewService) -> DemoRunResult:
    if scenario_id == "M7-DEMO-01":
        return DemoRunResult(
            module_id="M7",
            scenario_id=scenario_id,
            title="五维全息自由追问与随境八股克制护栏",
            upstream_inputs=[{"label": "M5 SENT INTERVIEW 令牌", "detail": "camera_required=False，无固定步骤、零伪代码"}],
            steps=[
                WorkflowStepTrace(seq=1, title="装配五维人物拼图", status="PASS", detail=f"共 {len(FIVE_PORTRAIT_FACETS)} 个人物切面，按模糊度动态提示"),
                WorkflowStepTrace(seq=2, title="随境八股克制护栏", status="INFO", detail="仅在候选人刚提到具体技术时穿插，单场最多 2 次且不连续"),
            ],
            output_envelope={"facets": FIVE_PORTRAIT_FACETS, "intents": list(TACTICAL_INTENTS)},
            emitted_events=[],
        )

    if scenario_id == "M7-DEMO-02":
        ev = HandoffEventRecord(
            event_id="evt_demo_m7_02",
            event_type=HandoffEventType.INTERVIEW_COMPLETED,
            producer_module="M7",
            subject_id="cand_demo_m7_02",
            target_modules=["M8", "M10"],
            dispatch_status="SANDBOX_ISOLATED",
            detail="完赛附带 person_portrait 触发 M8 终审报告与 M10 经验观察",
        )
        return DemoRunResult(
            module_id="M7",
            scenario_id=scenario_id,
            title="四源底案施压与习惯/性格侧写",
            upstream_inputs=[
                {"label": "M3/M9 疑点与相似骨架", "detail": "定制开场与诚实度核验"},
                {"label": "M3 开源 git diff", "detail": "自然追问真实开发边界与取舍"},
                {"label": "M3 Docker 盲测 Bug", "detail": "观察是坦诚内归因还是甩锅外部"},
                {"label": "M6 笔试表现", "detail": "切入日常排障、自测与 AI 协作习惯"},
            ],
            steps=[
                WorkflowStepTrace(seq=1, title="原话绑定人物侧写", status="PASS", detail="提取 habit_signal / personality_signal / knowledge_signal"),
                WorkflowStepTrace(seq=2, title="糟糕架构提议辨伪", status="PASS", detail="盲从迎合 -> BAIT_SWALLOWED（只降不升）；守底线反驳 -> BAIT_DEFEATED"),
            ],
            output_envelope={"sources": ["M3_HYP", "M3_DIFF", "M3_UX", "M6_NOTES"], "fixed_flow": False},
            emitted_events=[ev],
        )

    if scenario_id == "M7-DEMO-03":
        sample_events = [
            AntiCheatEvent(event_type="COPY_BLOCKED", detail="拦截 Ctrl+C"),
            AntiCheatEvent(event_type="IME_ANOMALY", detail="瞬时注入 180 字"),
            AntiCheatEvent(event_type="FULLSCREEN_EXIT", detail="退出全屏"),
            AntiCheatEvent(event_type="WINDOW_BLUR", detail="切换至其他窗口", duration_ms=4200),
            AntiCheatEvent(event_type="SPLIT_SCREEN_SUSPECTED", detail="可视宽度骤降 45%"),
        ]
        level, auto_sub, summary = evaluate_focus_violation(sample_events, InterviewFocusPolicy(warn_limit=1, critical_limit=3))
        return DemoRunResult(
            module_id="M7",
            scenario_id=scenario_id,
            title="三位一体防作弊护栏与边界声明",
            upstream_inputs=[{"label": "前端三大防线事件流", "detail": "禁复制水印 / 输入法与分屏 / 全屏防切屏"}],
            steps=[
                WorkflowStepTrace(seq=1, title="聚合分级判定", status="WARN", detail=f"等级={level.value}，auto_submit={auto_sub}：{summary}"),
                WorkflowStepTrace(seq=2, title="诚实声明纯浏览器边界", status="INFO", detail="不谎称可物理锁死 Alt+Tab，预留 KioskClientProtocol"),
            ],
            output_envelope={"level": level.value, "boundary": BrowserOnlyBoundaryInfo.describe()},
            emitted_events=[],
        )

    raise KeyError(f"未知的 M7 演示剧本：{scenario_id}")
