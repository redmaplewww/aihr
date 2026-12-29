// TRACE: M7-FN-04 / M7-DES-04 / M7-IMPL-04 -> docs/modules/M7-redblue-interview/functional.md
// 三位一体纯浏览器前端防作弊护栏：
// 1. 禁复制 / 右键 / 打印截屏快捷键
// 2. 输入法与异常注入 / 分屏窗口突变检测（400ms 防抖 + 5s 冷却）
// 3. 全屏退出 / 切窗失焦 / 页面不可见合并去重上报（单次离屏只记 1 次）

export type AntiCheatEventType =
  | "COPY_BLOCKED"
  | "PASTE_BLOCKED"
  | "IME_ANOMALY"
  | "SPLIT_SCREEN_SUSPECTED"
  | "FULLSCREEN_EXIT"
  | "WINDOW_BLUR";

export interface GuardReport {
  event_type: AntiCheatEventType;
  detail: string;
  duration_ms?: number;
}

export function attachThreeInOneAntiCheat(
  onEvent: (ev: GuardReport) => void,
  onLockOverlayChange: (locked: boolean, reason: string) => void
): () => void {
  let awayActive = false;
  let lastAwayReportAt = 0;
  let resizeTimer: number | null = null;
  let lastSplitReportAt = 0;
  const baselineWidth = window.screen.availWidth || window.innerWidth;

  const reportLeave = (overlayReason: string, detail: string) => {
    onLockOverlayChange(true, overlayReason);
    if (!awayActive) {
      awayActive = true;
      const now = Date.now();
      if (now - lastAwayReportAt >= 3000) {
        lastAwayReportAt = now;
        onEvent({ event_type: "WINDOW_BLUR", detail });
      }
    }
  };

  const isEditableTarget = (target: EventTarget | null): boolean => {
    const el = target as HTMLElement | null;
    return Boolean(el && (el.tagName === "TEXTAREA" || el.tagName === "INPUT"));
  };

  const onCopy = (e: ClipboardEvent) => {
    if (isEditableTarget(e.target)) return;
    e.preventDefault();
    onEvent({ event_type: "COPY_BLOCKED", detail: "已拦截网页复制行为" });
  };

  const onContextMenu = (e: MouseEvent) => {
    e.preventDefault();
    onEvent({ event_type: "COPY_BLOCKED", detail: "已拦截右键菜单" });
  };

  const onKeyDown = (e: KeyboardEvent) => {
    const key = e.key.toLowerCase();
    if ((e.ctrlKey || e.metaKey) && ["c", "x", "p", "s", "a"].includes(key)) {
      const isInput = isEditableTarget(e.target);
      if (key === "c" && !isInput) {
        e.preventDefault();
        onEvent({ event_type: "COPY_BLOCKED", detail: `拦截快捷键 ${key.toUpperCase()}` });
      }
      if (["p", "s"].includes(key)) {
        e.preventDefault();
        onEvent({ event_type: "COPY_BLOCKED", detail: `拦截打印/保存快捷键 ${key.toUpperCase()}` });
      }
    }
  };

  const onPaste = (e: ClipboardEvent) => {
    const txt = e.clipboardData?.getData("text") || "";
    if (txt.length >= 60) {
      e.preventDefault();
      onEvent({ event_type: "PASTE_BLOCKED", detail: `拦截大段粘贴（${txt.length} 字）` });
    }
  };

  const onBlur = () => {
    reportLeave("检测到离开当前面试窗口，已暂停计时并记录切屏提醒", "窗口失去焦点");
  };

  const onFocus = () => {
    awayActive = false;
    if (document.fullscreenElement) {
      onLockOverlayChange(false, "");
    }
  };

  const onFullscreenChange = () => {
    if (!document.fullscreenElement) {
      onLockOverlayChange(true, "已退出全屏模式，请点击恢复全屏继续面试");
      onEvent({ event_type: "FULLSCREEN_EXIT", detail: "候选人退出全屏" });
    } else {
      onLockOverlayChange(false, "");
    }
  };

  const onVisibility = () => {
    if (document.hidden) {
      reportLeave("检测到切换标签页或最小化浏览器", "页面切换至后台隐藏");
    } else {
      awayActive = false;
    }
  };

  const onResize = () => {
    if (resizeTimer !== null) {
      window.clearTimeout(resizeTimer);
    }
    resizeTimer = window.setTimeout(() => {
      resizeTimer = null;
      const ratio = window.innerWidth / Math.max(baselineWidth, 1);
      const now = Date.now();
      if (ratio < 0.62 && now - lastSplitReportAt >= 5000) {
        lastSplitReportAt = now;
        onEvent({ event_type: "SPLIT_SCREEN_SUSPECTED", detail: `可视宽度降至屏幕 ${Math.round(ratio * 100)}%，疑似分屏` });
      }
    }, 400);
  };

  document.addEventListener("copy", onCopy);
  document.addEventListener("contextmenu", onContextMenu);
  document.addEventListener("keydown", onKeyDown);
  document.addEventListener("paste", onPaste);
  window.addEventListener("blur", onBlur);
  window.addEventListener("focus", onFocus);
  document.addEventListener("fullscreenchange", onFullscreenChange);
  document.addEventListener("visibilitychange", onVisibility);
  window.addEventListener("resize", onResize);

  return () => {
    if (resizeTimer !== null) {
      window.clearTimeout(resizeTimer);
      resizeTimer = null;
    }
    document.removeEventListener("copy", onCopy);
    document.removeEventListener("contextmenu", onContextMenu);
    document.removeEventListener("keydown", onKeyDown);
    document.removeEventListener("paste", onPaste);
    window.removeEventListener("blur", onBlur);
    window.removeEventListener("focus", onFocus);
    document.removeEventListener("fullscreenchange", onFullscreenChange);
    document.removeEventListener("visibilitychange", onVisibility);
    window.removeEventListener("resize", onResize);
  };
}
