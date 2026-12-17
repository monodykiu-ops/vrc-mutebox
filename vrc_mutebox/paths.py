"""
VRC-MuteBox Runtime Path Resolution
Handles both normal Python source execution and PyInstaller `--onefile --windowed` frozen `.exe` builds.
"""
from __future__ import annotations

import os
import sys


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_resource_dir() -> str:
    """Returns directory containing bundled read-only assets (icons/, web/)."""
    if is_frozen():
        return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_user_data_dir() -> str:
    """
    Returns writable directory for `mutebox_config.json` and `startup_error.log`.
    Prefers portable placement next to `VRC-MuteBox.exe`, falling back to `%APPDATA%\\VRC-MuteBox`
    if the executable sits in a write-protected system folder.
    """
    if not is_frozen():
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    probe_file = os.path.join(exe_dir, ".mutebox_write_test")
    try:
        with open(probe_file, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(probe_file)
        return exe_dir
    except OSError:
        appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
        fallback = os.path.join(appdata, "VRC-MuteBox")
        os.makedirs(fallback, exist_ok=True)
        return fallback
