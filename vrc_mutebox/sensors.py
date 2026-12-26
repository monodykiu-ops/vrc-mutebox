"""
VRC-MuteBox Sensors — Zero-Dependency Music Player & Privacy-Safe Foreground App Detector
Uses Windows SMTC (GlobalSystemMediaTransportControls) for tray/browser/app media detection
with instant Win32 window-title fallback (< 1ms, zero pip dependencies) and safe cross-platform fallbacks.
"""
from __future__ import annotations

import atexit
import ctypes
import json
import os
import subprocess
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

_SMTC_PS_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function Await-WinRt($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    if (-not $netTask.Wait(1500)) { return $null }
    return $netTask.Result
}
[Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType=WindowsRuntime] | Out-Null
$mgr = Await-WinRt ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
while ($null -ne ($line = [Console]::In.ReadLine())) {
    if ($line -eq 'QUIT') { break }
    try {
        if ($null -eq $mgr) {
            $mgr = Await-WinRt ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
        }
        $target = $null
        if ($null -ne $mgr) {
            $cur = $mgr.GetCurrentSession()
            if ($null -ne $cur -and [string]$cur.GetPlaybackInfo().PlaybackStatus -eq 'Playing') {
                $target = $cur
            } else {
                foreach ($s in $mgr.GetSessions()) {
                    if ($null -ne $s -and [string]$s.GetPlaybackInfo().PlaybackStatus -eq 'Playing') {
                        $target = $s
                        break
                    }
                }
            }
        }
        if ($null -eq $target) {
            [Console]::Out.WriteLine('{"status":"None"}')
        } else {
            $props = Await-WinRt ($target.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
            $payload = @{
                status = 'Playing'
                artist = if ($null -ne $props -and $null -ne $props.Artist) { [string]$props.Artist } else { '' }
                title  = if ($null -ne $props -and $null -ne $props.Title)  { [string]$props.Title }  else { '' }
            } | ConvertTo-Json -Compress
            [Console]::Out.WriteLine($payload)
        }
    } catch {
        [Console]::Out.WriteLine('{"status":"Error"}')
    }
    [Console]::Out.Flush()
}
"""


def _format_smtc_track(artist: str, title: str) -> Optional[str]:
    clean_title = (title or "").strip()
    clean_artist = (artist or "").strip()
    if not clean_title:
        return None
    if clean_artist and clean_artist.lower() not in clean_title.lower():
        return f"{clean_artist} - {clean_title}"
    return clean_title


class _WindowsSMTCClient:
    """Persistent hidden PowerShell WinRT bridge for Windows 10/11 SMTC."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen] = None
        self._retry_after: float = 0.0

    def _ensure_proc(self) -> Optional[subprocess.Popen]:
        if sys.platform != "win32":
            return None
        if self._proc is not None and self._proc.poll() is None:
            return self._proc
        now = time.monotonic()
        if now < self._retry_after:
            return None
        try:
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            self._proc = subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-WindowStyle",
                    "Hidden",
                    "-Command",
                    _SMTC_PS_SCRIPT,
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=creation_flags,
            )
            return self._proc
        except Exception:
            self._proc = None
            self._retry_after = now + 30.0
            return None

    def query_playing_track(self) -> Optional[str]:
        with self._lock:
            proc = self._ensure_proc()
            if proc is None or proc.stdin is None or proc.stdout is None:
                return None
            try:
                proc.stdin.write("POLL\n")
                proc.stdin.flush()
                line = proc.stdout.readline()
                if not line:
                    raise OSError("SMTC helper closed stdout")
                data = json.loads(line)
                if isinstance(data, dict) and data.get("status") == "Playing":
                    return _format_smtc_track(
                        str(data.get("artist", "")),
                        str(data.get("title", "")),
                    )
                return None
            except Exception:
                self._close_locked()
                self._retry_after = time.monotonic() + 15.0
                return None

    def _close_locked(self) -> None:
        proc = self._proc
        self._proc = None
        if proc is None:
            return
        try:
            if proc.stdin:
                proc.stdin.write("QUIT\n")
                proc.stdin.flush()
                proc.stdin.close()
        except Exception:
            pass
        try:
            proc.wait(timeout=0.5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        try:
            if proc.stdout:
                proc.stdout.close()
        except Exception:
            pass

    def close(self) -> None:
        with self._lock:
            self._close_locked()


_smtc_client = _WindowsSMTCClient()
atexit.register(_smtc_client.close)


def shutdown_music_sensors() -> None:
    """Cleanly terminates the background Windows SMTC helper process if running."""
    _smtc_client.close()


def detect_smtc_music() -> Optional[str]:
    """Reads currently playing media from Windows 10/11 SMTC (supports tray & browsers)."""
    if sys.platform != "win32":
        return None
    return _smtc_client.query_playing_track()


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

    smtc_track = detect_smtc_music()
    if smtc_track:
        return smtc_track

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
