"""Safe integration with Windows' built-in Mobile Hotspot settings."""
from __future__ import annotations

import os
import sys


def open_mobile_hotspot_settings() -> tuple[bool, str]:
    """Open native Windows settings; the user controls hotspot state and sharing."""
    if sys.platform != "win32":
        return False, "Windows Mobile Hotspot is available only on Windows 10/11."
    try:
        os.startfile("ms-settings:network-mobilehotspot")  # type: ignore[attr-defined]
    except OSError as exc:
        return False, f"Could not open Windows Mobile Hotspot settings: {exc}"
    return True, "Windows Mobile Hotspot settings opened. Turn Mobile hotspot on there."


def hotspot_capability_message() -> str:
    if sys.platform != "win32":
        return "Use Windows 10/11 to create a Wi-Fi hotspot from this PC."
    return (
        "Venus uses the hotspot built into Windows. Windows controls the Wi-Fi "
        "name, password, adapter compatibility and which internet connection "
        "is shared. Your PC must have a compatible Wi-Fi adapter."
    )
