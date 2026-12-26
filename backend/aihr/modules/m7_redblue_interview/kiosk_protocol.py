# TRACE: M7-FN-04 / M7-DES-04 / M7-IMPL-04 -> docs/modules/M7-redblue-interview/functional.md
"""可选桌面锁壳（Kiosk）扩展协议（诚实声明纯浏览器无法物理锁死 Alt+Tab）。"""

from __future__ import annotations

from typing import Any, Protocol


class KioskClientProtocol(Protocol):
    """未来如需操作系统级进程锁屏，可接入 Tauri/Electron/Native 客户端实现本协议。"""

    def is_active(self) -> bool: ...
    def lock_window(self, session_id: str) -> bool: ...
    def release_window(self, session_id: str) -> bool: ...
    def heartbeat(self, session_id: str) -> dict[str, Any]: ...


class BrowserOnlyBoundaryInfo:
    """向管理端与候选人端诚实声明当前纯浏览器防护边界。"""

    @staticmethod
    def describe() -> dict[str, Any]:
        return {
            "mode": "BROWSER_THREE_IN_ONE",
            "camera_required": False,
            "physical_alt_tab_lock": False,
            "statement": "纯浏览器端启用禁复制+Canvas水印、输入法/粘贴/分屏检测、全屏防切屏遮罩；受限于浏览器安全沙箱，无法在操作系统层物理锁死 Alt+Tab，如需强锁屏可对接 KioskClientProtocol 桌面壳。",
        }
