# TRACE: M7-DEMO-01 / M7-DEMO-02 / M7-DEMO-03 -> docs/modules/M7-redblue-interview/functional.md
"""M7 四格沙盘可回放演示剧本。"""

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
from .playbooks import SEVEN_LAYERS
from .service import InterviewService

M7_DEMO_CATALOG: list[dict[str, str]] = [
    {
        "scenario_id": "M7-DEMO-01",
        "title": "七层四维立体深挖状态机",
        "summary": "展示 D1..D7 七层追问链路（已移除旧版 25s 快问），空话死磕不跳题并锁死 EVADED。",
    },
    {
        "scenario_id": "M7-DEMO-02",
        "title": "四源弹药合围与谬误辨伪",
        "summary": "展示如何同时装配 M3/M9 疑点、开源 git diff、Docker 盲测 Bug 与 M6 笔试设计笔记发起 D7 对质。",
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
            title="七层四维立体深挖状态机",
            upstream_inputs=[{"label": "M5 SENT INTERVIEW 令牌", "detail": "camera_required=False，无 25s 快问打断"}],
            steps=[
                WorkflowStepTrace(seq=1, title="装配 D1..D7 七层剧本", status="PASS", detail=f"共 {len(SEVEN_LAYERS)} 层深度追问"),
                WorkflowStepTrace(seq=2, title="空话反闪避机制", status="WARN", detail="横向换招追问，连续 2 次空话锁死 EVADED"),
            ],
            output_envelope={"layers": SEVEN_LAYERS},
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
            detail="完赛触发 M8 终审报告合成与 M10 经验观察",
        )
        return DemoRunResult(
            module_id="M7",
            scenario_id=scenario_id,
            title="四源弹药合围与谬误辨伪",
            upstream_inputs=[
                {"label": "M3/M9 疑点与相似模板", "detail": "供核对原创归属"},
                {"label": "M3 开源 git diff 净改动", "detail": "仅改动 README 与 Logo"},
                {"label": "M3 Docker 盲盒用户 Bug", "detail": "点击提交报 500"},
                {"label": "M6 笔试 design_notes[]", "detail": "候选人自述做幂等重试"},
            ],
            steps=[
                WorkflowStepTrace(seq=1, title="合围四源证据弹药", status="PASS", detail="D7_CROSS_SOURCE_CONFRONT 自动引用源锚点温和核对"),
                WorkflowStepTrace(seq=2, title="合理谬误辨伪测试", status="PASS", detail="盲目赞同无限重试 -> BAIT_SWALLOWED；冷静反驳 -> BAIT_DEFEATED"),
            ],
            output_envelope={"sources": ["M3_M9_HYPOTHESIS", "M3_OSS_GIT_DIFF", "M3_DOCKER_BLIND_UX", "M6_EXAM_DESIGN_NOTES"]},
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
