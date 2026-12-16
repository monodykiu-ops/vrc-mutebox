"""
VRC-MuteBox Sensors — Zero-Dependency Music Player & Privacy-Safe Foreground App Detector
Uses ctypes Win32 APIs on Windows (< 1ms, no subprocess overhead, zero pip dependencies)
with safe cross-platform fallbacks on macOS/Linux.
"""
from __future__ import annotations

import ctypes
import os
import sys
from typing import Dict, Optional, Tuple

# Known desktop music player executables -> idle window titles to ignore
MUSIC_PLAYERS: Dict[str, Tuple[str, ...]] = {
    "spotify.exe": ("spotify", "spotify free", "spotify premium"),
    "cloudmusic.exe": ("网易云音乐", "桌面歌词"),
    "qqmusic.exe": ("qq音乐", "桌面歌词"),
    "kugou.exe": ("酷狗音乐",),
    "kuwomusic.exe": ("酷我音乐",),
    "applemusic.exe": ("apple music",),
    "foobar2000.exe": ("foobar2000",),
    "musicbee.exe": ("musicbee",),
    "aimp.exe": ("aimp",),
}

# Privacy-safe foreground process aliases (never leaks private chat/browser window titles!)
SAFE_APP_ALIASES: Dict[str, str] = {
    "vrchat.exe": "🥽 VRChat 游玩中",
    "unity.exe": "🛠️ Unity 改模中",
    "blender.exe": "🎨 Blender 建模中",
    "photoshop.exe": "🖌️ PS 改贴图中",
    "substance_painter.exe": "🖌️ SP 画贴图中",
    "code.exe": "💻 写代码中",
    "obs64.exe": "🎥 OBS 录制/直播中",
}


def _get_win32_process_basename(pid: int) -> str:
    if sys.platform != "win32" or pid <= 0:
        return ""
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        buf_len = ctypes.c_ulong(512)
        buf = ctypes.create_unicode_buffer(512)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(buf_len)):
            return os.path.basename(buf.value).lower()
        return ""
    finally:
        kernel32.CloseHandle(handle)


def detect_playing_music() -> Optional[str]:
    """
    Scans top-level desktop windows on Windows to extract 'Track - Artist' from running music apps.
    Returns None if no active track is detected or on non-Windows platforms.
    """
    if sys.platform != "win32":
        return None

    user32 = ctypes.windll.user32
    found_tracks = []

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def enum_cb(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 1 or length > 220:
            return True

        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.strip()
        if not title or " - " not in title:
            return True

        pid = ctypes.c_ulong(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        exe_name = _get_win32_process_basename(pid.value)
        if exe_name in MUSIC_PLAYERS:
            idle_names = MUSIC_PLAYERS[exe_name]
            if title.lower() not in idle_names:
                # Strip trailing player suffix like " - Kugou" or " - foobar2000"
                cleaned = title
                for suffix in (" - foobar2000", " - MusicBee", " - VLC media player"):
                    if cleaned.endswith(suffix):
                        cleaned = cleaned[: -len(suffix)].strip()
                found_tracks.append(cleaned)
                return False
        return True

    try:
        user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
    except Exception:
        return None

    return found_tracks[0] if found_tracks else None


def detect_safe_foreground_status() -> str:
    """
    Returns a privacy-safe label describing the foreground application
    (never returns raw window titles).
    """
    if sys.platform != "win32":
        return "🥽 VRChat 在线"

    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return "🖥️ 桌面切屏中"
        pid = ctypes.c_ulong(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        exe_name = _get_win32_process_basename(pid.value)
        if not exe_name:
            return "🖥️ 桌面切屏中"
        return SAFE_APP_ALIASES.get(exe_name, "🖥️ 桌面切屏中")
    except Exception:
        return "🥽 VRChat 在线"
