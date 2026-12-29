# TRACE: M7-FN-04 / M7-DES-04 / M7-IMPL-04 / M7-DEMO-03 -> docs/modules/M7-redblue-interview/functional.md
"""M7 三位一体前端防作弊护栏聚合器（禁复制水印 / 输入法焦点分屏 / 全屏防切屏 + 同类事件时间窗去重）。"""

from __future__ import annotations

from datetime import datetime, timezone

from aihr.kernel.envelopes import AntiCheatEvent, FocusViolationLevel, InterviewFocusPolicy

_HEAVY_EVENTS = {"FULLSCREEN_EXIT", "WINDOW_BLUR", "SPLIT_SCREEN_SUSPECTED"}
_LIGHT_EVENTS = {"COPY_BLOCKED", "PASTE_BLOCKED", "IME_ANOMALY"}
DEDUP_WINDOW_SECONDS = 4.0
_VIOLATION_RANK: dict[FocusViolationLevel, int] = {
    FocusViolationLevel.CLEAN: 0,
    FocusViolationLevel.WARN: 1,
    FocusViolationLevel.CRITICAL: 2,
}


def max_violation_level(
    existing: FocusViolationLevel | str,
    candidate: FocusViolationLevel | str,
) -> FocusViolationLevel:
    """防作弊等级单调不降：已判定的更高等级严禁被后续事件覆盖降级。"""
    a = existing if isinstance(existing, FocusViolationLevel) else FocusViolationLevel(str(existing))
    b = candidate if isinstance(candidate, FocusViolationLevel) else FocusViolationLevel(str(candidate))
    return a if _VIOLATION_RANK[a] >= _VIOLATION_RANK[b] else b


def parse_iso_ts(raw: str) -> datetime | None:
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


_parse_iso_ts = parse_iso_ts


def is_duplicate_or_stale_event(
    existing_events: list[AntiCheatEvent],
    incoming: AntiCheatEvent,
    window_seconds: float = DEDUP_WINDOW_SECONDS,
) -> bool:
    """仅比对同类最新已记录事件：格式非法、4 秒窗内重复或时间戳早于上次记录（倒拨/伪造）均视为无效重复。"""
    in_ts = parse_iso_ts(incoming.occurred_at)
    if in_ts is None:
        return True
    prev_ts: datetime | None = None
    for ev in reversed(existing_events):
        if ev.event_type == incoming.event_type:
            prev_ts = parse_iso_ts(ev.occurred_at)
            if prev_ts is not None:
                break
    if prev_ts is None:
        return False
    delta = (in_ts - prev_ts).total_seconds()
    return delta < window_seconds


def deduplicate_anti_cheat_events(
    events: list[AntiCheatEvent],
    window_seconds: float = DEDUP_WINDOW_SECONDS,
) -> list[AntiCheatEvent]:
    """按 event_type 对短时间窗（默认 4 秒）内重复、非法或倒拨时间戳的噪声事件做合并去重，不同类型事件互不影响。"""
    kept: list[AntiCheatEvent] = []
    last_kept_ts: dict[str, datetime] = {}
    for ev in events:
        ts = parse_iso_ts(ev.occurred_at)
        if ts is None:
            continue
        prev_ts = last_kept_ts.get(ev.event_type)
        if prev_ts is not None and (ts - prev_ts).total_seconds() < window_seconds:
            continue
        kept.append(ev)
        last_kept_ts[ev.event_type] = ts
    return kept


def evaluate_focus_violation(
    events: list[AntiCheatEvent],
    policy: InterviewFocusPolicy,
) -> tuple[FocusViolationLevel, bool, str]:
    """根据 M1 岗位切屏策略评定 CLEAN | WARN | CRITICAL 及是否触发自动收卷。"""
    effective_events = deduplicate_anti_cheat_events(events)
    heavy_count = sum(1 for e in effective_events if e.event_type in _HEAVY_EVENTS)
    light_count = sum(1 for e in effective_events if e.event_type in _LIGHT_EVENTS)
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
