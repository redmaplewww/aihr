# TRACE: M7-FN-04 / M7-DES-04 / M7-IMPL-04 / M7-DEMO-03 -> docs/modules/M7-redblue-interview/functional.md
"""M7 三位一体前端防作弊护栏聚合器（禁复制水印 / 输入法焦点分屏 / 全屏防切屏）。"""

from __future__ import annotations

from aihr.kernel.envelopes import AntiCheatEvent, FocusViolationLevel, InterviewFocusPolicy

_HEAVY_EVENTS = {"FULLSCREEN_EXIT", "WINDOW_BLUR", "SPLIT_SCREEN_SUSPECTED"}
_LIGHT_EVENTS = {"COPY_BLOCKED", "PASTE_BLOCKED", "IME_ANOMALY"}


def evaluate_focus_violation(
    events: list[AntiCheatEvent],
    policy: InterviewFocusPolicy,
) -> tuple[FocusViolationLevel, bool, str]:
    """根据 M1 岗位切屏策略评定 CLEAN | WARN | CRITICAL 及是否触发自动收卷。"""
    heavy_count = sum(1 for e in events if e.event_type in _HEAVY_EVENTS)
    light_count = sum(1 for e in events if e.event_type in _LIGHT_EVENTS)
    total_weighted = heavy_count + (light_count // 2)

    if heavy_count >= policy.critical_limit or total_weighted >= policy.critical_limit + 1:
        return (
            FocusViolationLevel.CRITICAL,
            bool(policy.auto_submit_on_critical),
            f"检测到高频离屏/全屏退出（重度事件 {heavy_count} 次，轻度 {light_count} 次），已标记 CRITICAL",
        )
    if heavy_count >= policy.warn_limit or light_count >= 1:
        return (
            FocusViolationLevel.WARN,
            False,
            f"检测到防作弊提醒事件（重度 {heavy_count} 次，轻度 {light_count} 次），已静默记录供终审参考",
        )
    return FocusViolationLevel.CLEAN, False, "全程保持全屏专注，无异常操作"
