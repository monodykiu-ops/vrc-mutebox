"""
VRC-MuteBox Sensors — Zero-Dependency Music Player & Privacy-Safe Foreground App Detector
Uses ctypes Win32 APIs on Windows (< 1ms, no subprocess overhead, zero pip dependencies)
with safe cross-platform fallbacks on macOS/Linux.
"""
from __future__ import annotations

import ctypes
import os
import sys
import threading
import time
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
    "vlc.exe": ("vlc media player",),
    "lx-music-desktop.exe": ("洛雪音乐助手", "lx music"),
    "yesplaymusic.exe": ("yesplaymusic",),
    "potplayermini64.exe": ("potplayer",),
    "potplayermini.exe": ("potplayer",),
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


_player_cache = threading.local()


def _read_track(user32, hwnd: int, expected_pid: int = 0):
    if not user32.IsWindowVisible(hwnd):
        return None
    length = user32.GetWindowTextLengthW(hwnd)
    if not 1 < length <= 220:
        return None
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    title = buf.value.strip()
    if " - " not in title:
        return None

    # Revalidate ownership before using a title, even for a cached handle.
    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if expected_pid and pid.value != expected_pid:
        return None
    exe = _get_win32_process_basename(pid.value)
    if exe not in MUSIC_PLAYERS or title.lower() in MUSIC_PLAYERS[exe]:
        return None
    for suffix in (
        " - foobar2000",
        " - MusicBee",
        " - VLC media player",
        " - PotPlayer",
        " - 网易云音乐",
        " - QQ音乐",
        " - 酷狗音乐",
        " - 酷我音乐",
        " - Spotify",
    ):
        if title.endswith(suffix):
            title = title[:-len(suffix)].strip()
    return title, pid.value


def detect_playing_music() -> Optional[str]:
    if sys.platform != "win32":
        return None

    user32 = ctypes.windll.user32
    now = time.monotonic()
    cached = getattr(_player_cache, "window", None)
    try:
        # Periodically reconsider other players in Windows enumeration order.
        foreground = user32.GetForegroundWindow()
        if cached and now < cached[2] and foreground == cached[3]:
            track = _read_track(user32, cached[0], cached[1])
            if track:
                return track[0]
        _player_cache.window = None
        result = None

        @ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_ssize_t)
        def enum_cb(hwnd, _lparam):
            nonlocal result
            track = _read_track(user32, hwnd)
            if not track:
                return True
            result, pid = track
            _player_cache.window = (hwnd, pid, now + 10, foreground)
            return False

        user32.EnumWindows(enum_cb, 0)
        return result
    except Exception:
        _player_cache.window = None
        return None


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
