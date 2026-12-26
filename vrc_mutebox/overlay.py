"""
VRC-MuteBox Desktop Floating Overlay (PC VRChat Edition)
100% Zero-Dependency Native Tkinter + Win32 API Floating UI:
  1. Always-on-Top Mini Status Pill (shows live VRChat overhead bubble text)
  2. Global Hotkey (default Alt+Q) Bottom-Center Quick Chat Bar with automatic focus return to VRChat
  3. Compact Expandable Floating Control Drawer (quick phrases, toggles, templates & settings — no browser needed)
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
import sys
import threading
import tkinter as tk
from tkinter import messagebox
from typing import Any, Callable, Dict, List, Optional, Tuple

from .engine import MuteBoxEngine
from .i18n import normalize_lang, t
from .paths import get_resource_dir

# Win32 Constants
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
WM_RELOAD_HOTKEYS = 0x0400 + 42

ERROR_ALREADY_EXISTS = 183

HOTKEY_ID_CHAT = 100
HOTKEY_ID_TICKER = 101
HOTKEY_ID_AFK = 102
HOTKEY_ID_PHRASE_BASE = 200  # 201..208 -> Alt+1..Alt+8

VK_MAP: Dict[str, int] = {
    **{chr(c): c for c in range(ord("A"), ord("Z") + 1)},
    **{str(d): ord(str(d)) for d in range(10)},
    **{f"F{i}": 0x6F + i for i in range(1, 13)},
    "SPACE": 0x20,
    "TAB": 0x09,
    "RETURN": 0x0D,
    "ENTER": 0x0D,
    "`": 0xC0,
    "TILDE": 0xC0,
}

KAOMOJIS: List[str] = [
    "(≧▽≦)/",
    "(´・ω・`)",
    "(*´∀`)~♥",
    "(๑•̀ㅂ•́)و✧",
    "(つ´ω`)つ",
    "Σ(っ °Д °;)っ",
    "❓",
    "✨",
]

# Cyber-Slate Color Palette
BG_DARK = "#0b1120"
BG_CARD = "#111827"
BG_INPUT = "#030712"
BG_BTN = "#1e293b"
BG_BTN_HOVER = "#334155"
BORDER_CYAN = "#06b6d4"
BORDER_SUBTLE = "#1f2937"
ACCENT_CYAN = "#22d3ee"
ACCENT_BLUE = "#2563eb"
ACCENT_GREEN = "#10b981"
ACCENT_AMBER = "#f59e0b"
TEXT_MAIN = "#f8fafc"
TEXT_MUTED = "#94a3b8"
TEXT_DIM = "#64748b"


def enable_high_dpi() -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def parse_hotkey_spec(spec: str) -> Tuple[int, int]:
    """Parses e.g. 'Alt+Q', 'Ctrl+Space', 'F8' into Win32 (modifiers, vk_code)."""
    parts = [p.strip().upper() for p in (spec or "ALT+Q").split("+") if p.strip()]
    mods = 0
    vk = 0x51  # Default 'Q'
    for part in parts:
        if part in ("ALT", "MENU"):
            mods |= MOD_ALT
        elif part in ("CTRL", "CONTROL"):
            mods |= MOD_CONTROL
        elif part == "SHIFT":
            mods |= MOD_SHIFT
        elif part in ("WIN", "SUPER"):
            mods |= MOD_WIN
        elif part in VK_MAP:
            vk = VK_MAP[part]
        elif len(part) == 1 and ("A" <= part <= "Z" or "0" <= part <= "9"):
            vk = ord(part)
        else:
            raise ValueError(f"无法识别的按键: {part}")
    return mods, vk


def get_toplevel_hwnd(win: tk.Misc) -> int:
    if sys.platform != "win32":
        return 0
    user32 = ctypes.windll.user32
    wid = win.winfo_id()
    parent = user32.GetParent(wid)
    return parent if parent else wid


def force_win32_foreground(hwnd: int) -> None:
    """Reliably brings a window to foreground on Windows 10/11 using AttachThreadInput."""
    if sys.platform != "win32" or not hwnd:
        return
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    try:
        if not user32.IsWindow(hwnd):
            return
        fg_hwnd = user32.GetForegroundWindow()
        if fg_hwnd == hwnd:
            return
        fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None)
        cur_tid = kernel32.GetCurrentThreadId()
        attached = False
        if fg_tid and cur_tid and fg_tid != cur_tid:
            attached = bool(user32.AttachThreadInput(fg_tid, cur_tid, True))
        try:
            user32.BringWindowToTop(hwnd)
            user32.ShowWindow(hwnd, 5)  # SW_SHOW
            user32.SetForegroundWindow(hwnd)
            user32.SetFocus(hwnd)
        finally:
            if attached:
                user32.AttachThreadInput(fg_tid, cur_tid, False)
    except Exception:
        pass


class GlobalHotkeyManager:
    """Dedicated Win32 GetMessageW thread for zero-hook EAC-safe global hotkeys."""

    def __init__(self, on_hotkey: Callable[[int], None]) -> None:
        self._on_hotkey = on_hotkey
        self._thread_id: int = 0
        self._thread: Optional[threading.Thread] = None
        self._ready = threading.Event()
        self._reload_done = threading.Event()
        self._spec_lock = threading.Lock()
        self._chat_hotkey_spec: str = "Alt+Q"
        self._phrase_hotkeys_enabled: bool = True
        self._failed_hotkeys: List[str] = []

    def get_failed_hotkeys(self) -> List[str]:
        with self._spec_lock:
            return list(self._failed_hotkeys)

    def start(self, chat_hotkey: str, phrase_hotkeys: bool = True) -> List[str]:
        if sys.platform != "win32":
            return []
        with self._spec_lock:
            self._chat_hotkey_spec = chat_hotkey or "Alt+Q"
            self._phrase_hotkeys_enabled = phrase_hotkeys
            self._failed_hotkeys = []
        self._ready.clear()
        self._thread = threading.Thread(target=self._run, name="Win32Hotkeys", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=1.5)
        return self.get_failed_hotkeys()

    def reload(self, chat_hotkey: str, phrase_hotkeys: bool = True) -> List[str]:
        if sys.platform != "win32":
            return []
        with self._spec_lock:
            self._chat_hotkey_spec = chat_hotkey or "Alt+Q"
            self._phrase_hotkeys_enabled = phrase_hotkeys
        if self._thread_id and self._thread and self._thread.is_alive():
            self._reload_done.clear()
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, WM_RELOAD_HOTKEYS, 0, 0)
            self._reload_done.wait(timeout=1.0)
        return self.get_failed_hotkeys()

    def stop(self) -> None:
        if sys.platform == "win32" and self._thread_id:
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)

    def _register_all(self, registered_ids: List[int]) -> None:
        user32 = ctypes.windll.user32
        for hid in registered_ids:
            user32.UnregisterHotKey(None, hid)
        registered_ids.clear()

        with self._spec_lock:
            spec = self._chat_hotkey_spec
            enable_phrases = self._phrase_hotkeys_enabled

        try:
            mods, vk = parse_hotkey_spec(spec)
        except ValueError:
            mods, vk = MOD_ALT, 0x51
            spec = "Alt+Q"

        failed: List[str] = []
        if user32.RegisterHotKey(None, HOTKEY_ID_CHAT, mods | MOD_NOREPEAT, vk):
            registered_ids.append(HOTKEY_ID_CHAT)
        else:
            failed.append(spec)

        if user32.RegisterHotKey(None, HOTKEY_ID_TICKER, MOD_ALT | MOD_NOREPEAT, ord("M")):
            registered_ids.append(HOTKEY_ID_TICKER)
        else:
            failed.append("Alt+M")

        if user32.RegisterHotKey(None, HOTKEY_ID_AFK, MOD_ALT | MOD_NOREPEAT, ord("K")):
            registered_ids.append(HOTKEY_ID_AFK)
        else:
            failed.append("Alt+K")

        if enable_phrases:
            for idx in range(1, 9):
                hid = HOTKEY_ID_PHRASE_BASE + idx
                if user32.RegisterHotKey(None, hid, MOD_ALT | MOD_NOREPEAT, ord(str(idx))):
                    registered_ids.append(hid)
                else:
                    failed.append(f"Alt+{idx}")

        with self._spec_lock:
            self._failed_hotkeys = failed

    def _run(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._thread_id = kernel32.GetCurrentThreadId()
        registered_ids: List[int] = []
        self._register_all(registered_ids)
        self._ready.set()

        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY:
                self._on_hotkey(int(msg.wParam))
            elif msg.message == WM_RELOAD_HOTKEYS:
                self._register_all(registered_ids)
                self._reload_done.set()

        for hid in registered_ids:
            user32.UnregisterHotKey(None, hid)


class MuteBoxOverlayApp:
    """Native PC VRChat Always-on-Top Floating Overlay Application."""

    def __init__(self, engine: MuteBoxEngine) -> None:
        self.engine = engine
        self._mutex_handle = None

        enable_high_dpi()
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("VRC-MuteBox Overlay")
        ico_path = os.path.join(get_resource_dir(), "icons", "mutebox.ico")
        if sys.platform == "win32" and os.path.isfile(ico_path):
            try:
                self.root.iconbitmap(default=ico_path)
            except Exception:
                pass

        self._saved_game_hwnd: int = 0
        self._chat_open: bool = False
        self._drawer_open: bool = False
        self._active_tab: str = "phrases"  # 'phrases' | 'settings'
        self._typing_after_id: Optional[str] = None
        self._drag_offset: Tuple[int, int] = (0, 0)
        self._settings_labels: List[Tuple[tk.Label, str]] = []
        self._failed_hotkeys: List[str] = []

        self._screen_w = self.root.winfo_screenwidth()
        self._screen_h = self.root.winfo_screenheight()

        self._build_pill_window()
        self._build_chat_bar_window()
        self._build_drawer_window()

        self.hotkeys = GlobalHotkeyManager(self._dispatch_hotkey_from_thread)
        failed_hotkeys = self.hotkeys.start(
            chat_hotkey=str(self.engine.config.get("chatHotkey", "Alt+Q")),
            phrase_hotkeys=bool(self.engine.config.get("phraseHotkeysEnabled", True)),
        )
        self._sync_hotkey_status_ui(failed_hotkeys)

        self._ui_cache = {}
        self._apply_opacity()
        self._refresh_ui_loop()

    def _lang(self) -> str:
        return normalize_lang(self.engine.config.get("language", "zh"))

    def _t(self, key: str, **kwargs: Any) -> str:
        return t(self._lang(), key, **kwargs)

    def _get_virtual_screen_bounds(self) -> Tuple[int, int, int, int]:
        if sys.platform == "win32":
            try:
                user32 = ctypes.windll.user32
                vx = int(user32.GetSystemMetrics(76))  # SM_XVIRTUALSCREEN
                vy = int(user32.GetSystemMetrics(77))  # SM_YVIRTUALSCREEN
                vw = int(user32.GetSystemMetrics(78))  # SM_CXVIRTUALSCREEN
                vh = int(user32.GetSystemMetrics(79))  # SM_CYVIRTUALSCREEN
                if vw > 0 and vh > 0:
                    return vx, vy, vw, vh
            except Exception:
                pass
        return 0, 0, self._screen_w, self._screen_h

    # ------------------------------------------------------------------
    # 1. Always-On-Top Mini Status Pill
    # ------------------------------------------------------------------
    def _build_pill_window(self) -> None:
        self.pill_win = tk.Toplevel(self.root)
        self.pill_win.overrideredirect(True)
        self.pill_win.attributes("-topmost", True)
        self.pill_win.configure(bg=BORDER_CYAN)

        vx, vy, vw, vh = self._get_virtual_screen_bounds()
        cfg = self.engine.config
        px = cfg.get("pillX")
        py = cfg.get("pillY", 28)
        if px is None or not isinstance(px, int):
            px = max(20, self._screen_w - 430)
        else:
            px = max(vx, min(px, vx + vw - 120))
        py = max(vy, min(int(py), vy + vh - 38))
        self.pill_win.geometry(f"406x38+{px}+{py}")

        inner = tk.Frame(self.pill_win, bg=BG_DARK, padx=9, pady=5)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        self.pill_dot = tk.Label(
            inner, text="●", fg=ACCENT_GREEN, bg=BG_DARK, font=("Microsoft YaHei UI", 10, "bold")
        )
        self.pill_dot.pack(side="left", padx=(0, 5))

        self.pill_text = tk.Label(
            inner,
            text=self._t("pill_ready"),
            fg=TEXT_MAIN,
            bg=BG_DARK,
            anchor="w",
            font=("Microsoft YaHei UI", 9),
            cursor="fleur",
        )
        self.pill_text.pack(side="left", fill="x", expand=True)

        # Drag bindings on capsule background & label
        for widget in (inner, self.pill_dot, self.pill_text):
            widget.bind("<ButtonPress-1>", self._on_pill_drag_start)
            widget.bind("<B1-Motion>", self._on_pill_drag_move)
            widget.bind("<ButtonRelease-1>", self._on_pill_drag_end)

        btn_quit = tk.Label(
            inner,
            text="✕",
            fg=TEXT_DIM,
            bg=BG_DARK,
            padx=5,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        )
        btn_quit.pack(side="right")
        btn_quit.bind("<Button-1>", lambda _e: self.quit())
        btn_quit.bind("<Enter>", lambda _e: btn_quit.configure(fg="#f87171"))
        btn_quit.bind("<Leave>", lambda _e: btn_quit.configure(fg=TEXT_DIM))

        self.btn_drawer_toggle = tk.Label(
            inner,
            text=self._t("pill_panel"),
            fg=TEXT_MUTED,
            bg=BG_BTN,
            padx=7,
            pady=2,
            font=("Microsoft YaHei UI", 8, "bold"),
            cursor="hand2",
        )
        self.btn_drawer_toggle.pack(side="right", padx=(4, 4))
        self.btn_drawer_toggle.bind("<Button-1>", lambda _e: self.toggle_drawer())

        hk_label = str(self.engine.config.get("chatHotkey", "Alt+Q"))
        self.btn_pill_chat = tk.Label(
            inner,
            text=f"💬 {hk_label}",
            fg="#022c22",
            bg=ACCENT_CYAN,
            padx=7,
            pady=2,
            font=("Microsoft YaHei UI", 8, "bold"),
            cursor="hand2",
        )
        self.btn_pill_chat.pack(side="right", padx=(4, 2))
        self.btn_pill_chat.bind("<Button-1>", lambda _e: self.toggle_chat_bar())

    def _on_pill_drag_start(self, event: tk.Event) -> None:
        self._drag_offset = (event.x_root - self.pill_win.winfo_x(), event.y_root - self.pill_win.winfo_y())

    def _on_pill_drag_move(self, event: tk.Event) -> None:
        vx, vy, vw, vh = self._get_virtual_screen_bounds()
        nx = max(vx, min(event.x_root - self._drag_offset[0], vx + vw - 120))
        ny = max(vy, min(event.y_root - self._drag_offset[1], vy + vh - 38))
        self.pill_win.geometry(f"+{nx}+{ny}")
        if self._drawer_open:
            self._position_drawer_under_pill()

    def _on_pill_drag_end(self, _event: tk.Event) -> None:
        self.engine.update_config(
            {"pillX": self.pill_win.winfo_x(), "pillY": self.pill_win.winfo_y()}
        )

    # ------------------------------------------------------------------
    # 2. Alt+Q Bottom-Center Spotlight Quick Chat Bar
    # ------------------------------------------------------------------
    def _build_chat_bar_window(self) -> None:
        self.chat_win = tk.Toplevel(self.root)
        self.chat_win.overrideredirect(True)
        self.chat_win.attributes("-topmost", True)
        self.chat_win.configure(bg=ACCENT_CYAN)
        self.chat_win.withdraw()

        bar_w, bar_h = 580, 86
        bx = (self._screen_w - bar_w) // 2
        by = max(80, self._screen_h - 190)
        self.chat_win.geometry(f"{bar_w}x{bar_h}+{bx}+{by}")

        wrap = tk.Frame(self.chat_win, bg=BG_DARK, padx=12, pady=9)
        wrap.pack(fill="both", expand=True, padx=1, pady=1)

        top_row = tk.Frame(wrap, bg=BG_DARK)
        top_row.pack(fill="x")

        tk.Label(
            top_row,
            text="💬",
            fg=ACCENT_CYAN,
            bg=BG_DARK,
            font=("Segoe UI Emoji", 12),
        ).pack(side="left", padx=(0, 6))

        self.chat_var = tk.StringVar()
        self.chat_var.trace_add("write", self._on_chat_text_changed)

        self.chat_entry = tk.Entry(
            top_row,
            textvariable=self.chat_var,
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            insertbackground=ACCENT_CYAN,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#334155",
            highlightcolor=ACCENT_CYAN,
            font=("Microsoft YaHei UI", 12),
        )
        self.chat_entry.pack(side="left", fill="x", expand=True, ipady=4)
        self.chat_entry.bind("<Return>", self._on_chat_submit)
        self.chat_entry.bind("<Escape>", lambda _e: self.hide_chat_bar(restore_focus=True))
        # Prevent Alt key release after Alt+Q from stealing focus on Windows
        self.chat_entry.bind("<KeyRelease-Alt_L>", lambda _e: "break")
        self.chat_entry.bind("<KeyRelease-Alt_R>", lambda _e: "break")

        self.chat_counter_lbl = tk.Label(
            top_row,
            text="0/144",
            fg=TEXT_DIM,
            bg=BG_DARK,
            font=("Consolas", 9),
            padx=6,
        )
        self.chat_counter_lbl.pack(side="left")

        self.btn_chat_send = tk.Label(
            top_row,
            text=self._t("chat_send"),
            fg="#ffffff",
            bg=ACCENT_BLUE,
            padx=12,
            pady=5,
            font=("Microsoft YaHei UI", 9, "bold"),
            cursor="hand2",
        )
        self.btn_chat_send.pack(side="right")
        self.btn_chat_send.bind("<Button-1>", self._on_chat_submit)

        # Bottom Kaomoji + Hint Row
        bot_row = tk.Frame(wrap, bg=BG_DARK)
        bot_row.pack(fill="x", pady=(7, 0))

        for kao in KAOMOJIS:
            kb = tk.Label(
                bot_row,
                text=kao,
                fg=TEXT_MUTED,
                bg=BG_BTN,
                padx=6,
                pady=1,
                font=("Microsoft YaHei UI", 8),
                cursor="hand2",
            )
            kb.pack(side="left", padx=(0, 4))
            kb.bind("<Button-1>", lambda _e, k=kao: self._insert_kaomoji(k))
            kb.bind("<Enter>", lambda _e, w=kb: w.configure(fg=TEXT_MAIN, bg=BG_BTN_HOVER))
            kb.bind("<Leave>", lambda _e, w=kb: w.configure(fg=TEXT_MUTED, bg=BG_BTN))

        self.btn_chat_clear = tk.Label(
            bot_row,
            text=self._t("chat_clear"),
            fg="#fca5a5",
            bg="#3b181e",
            padx=7,
            pady=1,
            font=("Microsoft YaHei UI", 8),
            cursor="hand2",
        )
        self.btn_chat_clear.pack(side="right")
        self.btn_chat_clear.bind("<Button-1>", lambda _e: self._clear_and_return())

        self.lbl_chat_hint = tk.Label(
            bot_row,
            text=self._t("chat_hint"),
            fg=TEXT_DIM,
            bg=BG_DARK,
            font=("Microsoft YaHei UI", 8),
        )
        self.lbl_chat_hint.pack(side="right", padx=8)

    def _insert_kaomoji(self, kao: str) -> None:
        cur = self.chat_var.get()
        if len(cur) + len(kao) <= 144:
            self.chat_entry.insert(tk.END, kao)
        self.chat_entry.focus_force()

    def _on_chat_text_changed(self, *_args: Any) -> None:
        txt = self.chat_var.get()
        if len(txt) > 144:
            self.chat_var.set(txt[:144])
            txt = txt[:144]
        self.chat_counter_lbl.configure(
            text=f"{len(txt)}/144",
            fg=ACCENT_AMBER if len(txt) > 125 else TEXT_DIM,
        )
        if not self._chat_open:
            return
        has_text = bool(txt.strip())
        if has_text:
            self.engine.set_typing(True)
            if self._typing_after_id:
                self.root.after_cancel(self._typing_after_id)
            self._typing_after_id = self.root.after(
                4000, lambda: self.engine.set_typing(False)
            )
        else:
            if self._typing_after_id:
                self.root.after_cancel(self._typing_after_id)
                self._typing_after_id = None
            if self.engine.is_typing:
                self.engine.set_typing(False)

    def _capture_foreground_game_hwnd(self) -> None:
        if sys.platform != "win32":
            return
        user32 = ctypes.windll.user32
        fg = user32.GetForegroundWindow()
        if not fg:
            return
        pid = ctypes.c_ulong(0)
        user32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
        if pid.value != os.getpid():
            self._saved_game_hwnd = fg

    def show_chat_bar(self) -> None:
        self._capture_foreground_game_hwnd()
        self._chat_open = True
        self.chat_win.deiconify()
        self.chat_win.lift()
        self.chat_win.attributes("-topmost", True)
        hwnd = get_toplevel_hwnd(self.chat_win)
        force_win32_foreground(hwnd)
        self.chat_entry.focus_force()
        self.chat_entry.icursor(tk.END)
        # Second delayed focus pulse ensures focus stays locked after Alt+Q key release
        self.root.after(35, self.chat_entry.focus_force)

    def hide_chat_bar(self, restore_focus: bool = True) -> None:
        self._chat_open = False
        self.chat_win.withdraw()
        if self._typing_after_id:
            self.root.after_cancel(self._typing_after_id)
            self._typing_after_id = None
        if self.engine.is_typing:
            self.engine.set_typing(False)
        if restore_focus and self._saved_game_hwnd:
            force_win32_foreground(self._saved_game_hwnd)

    def toggle_chat_bar(self) -> None:
        if self._chat_open:
            self.hide_chat_bar(restore_focus=True)
        else:
            self.show_chat_bar()

    def _on_chat_submit(self, _event: Optional[tk.Event] = None) -> str:
        msg = self.chat_var.get().strip()
        self.chat_var.set("")
        if msg:
            self.engine.send_chat_message(msg, immediate=True)
        self.hide_chat_bar(restore_focus=True)
        return "break"

    def _clear_and_return(self) -> None:
        self.chat_var.set("")
        self.engine.clear_bubble()
        self.hide_chat_bar(restore_focus=True)

    # ------------------------------------------------------------------
    # 3. Compact Floating Control Drawer (No Browser Required!)
    # ------------------------------------------------------------------
    def _build_drawer_window(self) -> None:
        self.drawer_win = tk.Toplevel(self.root)
        self.drawer_win.overrideredirect(True)
        self.drawer_win.attributes("-topmost", True)
        self.drawer_win.configure(bg=BORDER_CYAN)
        self.drawer_win.withdraw()

        self.drawer_body = tk.Frame(self.drawer_win, bg=BG_DARK, padx=12, pady=10)
        self.drawer_body.pack(fill="both", expand=True, padx=1, pady=1)

        # Drawer Top Switch Bar
        top_toggles = tk.Frame(self.drawer_body, bg=BG_DARK)
        top_toggles.pack(fill="x", pady=(0, 8))

        self.btn_t_ticker = tk.Label(
            top_toggles,
            text="🎵 轮播: 开",
            fg=TEXT_MAIN,
            bg=BG_BTN,
            padx=8,
            pady=4,
            font=("Microsoft YaHei UI", 8, "bold"),
            cursor="hand2",
        )
        self.btn_t_ticker.pack(side="left", padx=(0, 5))
        self.btn_t_ticker.bind("<Button-1>", lambda _e: self._toggle_ticker())

        self.btn_t_afk = tk.Label(
            top_toggles,
            text="💤 AFK: 关",
            fg=TEXT_MUTED,
            bg=BG_BTN,
            padx=8,
            pady=4,
            font=("Microsoft YaHei UI", 8, "bold"),
            cursor="hand2",
        )
        self.btn_t_afk.pack(side="left", padx=(0, 5))
        self.btn_t_afk.bind("<Button-1>", lambda _e: self._toggle_afk())

        self.btn_t_sfx = tk.Label(
            top_toggles,
            text="🔔 提示音",
            fg=TEXT_MAIN,
            bg=BG_BTN,
            padx=8,
            pady=4,
            font=("Microsoft YaHei UI", 8, "bold"),
            cursor="hand2",
        )
        self.btn_t_sfx.pack(side="left", padx=(0, 5))
        self.btn_t_sfx.bind("<Button-1>", lambda _e: self._toggle_sfx())

        self.btn_t_clear = tk.Label(
            top_toggles,
            text=self._t("drawer_clear"),
            fg="#fca5a5",
            bg="#3b181e",
            padx=7,
            pady=4,
            font=("Microsoft YaHei UI", 8, "bold"),
            cursor="hand2",
        )
        self.btn_t_clear.pack(side="right")
        self.btn_t_clear.bind("<Button-1>", lambda _e: self.engine.clear_bubble())

        self.btn_t_lang = tk.Label(
            top_toggles,
            text=self._t("lang_toggle"),
            fg=ACCENT_CYAN,
            bg=BG_BTN,
            padx=7,
            pady=4,
            font=("Microsoft YaHei UI", 8, "bold"),
            cursor="hand2",
        )
        self.btn_t_lang.pack(side="right", padx=(0, 4))
        self.btn_t_lang.bind("<Button-1>", lambda _e: self._toggle_language())

        # Sub-Tab Switcher
        tab_bar = tk.Frame(self.drawer_body, bg=BG_CARD)
        tab_bar.pack(fill="x", pady=(0, 8))

        self.tab_btn_phrases = tk.Label(
            tab_bar,
            text=self._t("tab_phrases"),
            fg=ACCENT_CYAN,
            bg=BG_BTN,
            pady=5,
            font=("Microsoft YaHei UI", 9, "bold"),
            cursor="hand2",
        )
        self.tab_btn_phrases.pack(side="left", fill="x", expand=True)
        self.tab_btn_phrases.bind("<Button-1>", lambda _e: self._switch_tab("phrases"))

        self.tab_btn_settings = tk.Label(
            tab_bar,
            text=self._t("tab_settings"),
            fg=TEXT_MUTED,
            bg=BG_CARD,
            pady=5,
            font=("Microsoft YaHei UI", 9, "bold"),
            cursor="hand2",
        )
        self.tab_btn_settings.pack(side="left", fill="x", expand=True)
        self.tab_btn_settings.bind("<Button-1>", lambda _e: self._switch_tab("settings"))

        # Panel 1: Quick Phrases & Detected Music
        self.panel_phrases = tk.Frame(self.drawer_body, bg=BG_DARK)
        self.panel_phrases.pack(fill="both", expand=True)

        self.music_status_lbl = tk.Label(
            self.panel_phrases,
            text="🎵 音乐检测: 暂无播放",
            fg="#6ee7b7",
            bg="#06281e",
            anchor="w",
            padx=8,
            pady=4,
            font=("Microsoft YaHei UI", 8),
        )
        self.music_status_lbl.pack(fill="x", pady=(0, 7))

        self.hotkey_warn_lbl = tk.Label(
            self.panel_phrases,
            text="",
            fg="#fde68a",
            bg="#451a03",
            anchor="w",
            padx=8,
            pady=4,
            font=("Microsoft YaHei UI", 8),
            wraplength=368,
            justify="left",
        )

        phrases_scroll_wrap = tk.Frame(self.panel_phrases, bg=BG_DARK)
        phrases_scroll_wrap.pack(fill="both", expand=True)

        self.phrases_canvas = tk.Canvas(
            phrases_scroll_wrap,
            bg=BG_DARK,
            highlightthickness=0,
            bd=0,
        )
        self.phrases_scrollbar = tk.Scrollbar(
            phrases_scroll_wrap,
            orient="vertical",
            command=self.phrases_canvas.yview,
        )
        self.phrases_canvas.configure(yscrollcommand=self.phrases_scrollbar.set)
        self.phrases_canvas.pack(side="left", fill="both", expand=True)

        self.phrases_container = tk.Frame(self.phrases_canvas, bg=BG_DARK)
        self._phrases_canvas_win = self.phrases_canvas.create_window(
            (0, 0), window=self.phrases_container, anchor="nw"
        )
        self.phrases_container.bind("<Configure>", self._on_phrases_frame_configure)
        self.phrases_canvas.bind("<Configure>", self._on_phrases_canvas_configure)
        self.phrases_canvas.bind("<MouseWheel>", self._on_phrases_mousewheel)
        self.phrases_container.bind("<MouseWheel>", self._on_phrases_mousewheel)

        # Add New Quick Phrase Mini-Form
        add_box = tk.Frame(self.panel_phrases, bg=BG_DARK)
        add_box.pack(fill="x", pady=(8, 0))

        self.new_p_label = tk.Entry(
            add_box,
            width=10,
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            insertbackground=ACCENT_CYAN,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#334155",
            font=("Microsoft YaHei UI", 8),
        )
        self.new_p_label.pack(side="left", padx=(0, 4), ipady=3)
        self.new_p_label.insert(0, "🙏 谢谢")

        self.new_p_text = tk.Entry(
            add_box,
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            insertbackground=ACCENT_CYAN,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#334155",
            font=("Microsoft YaHei UI", 8),
        )
        self.new_p_text.pack(side="left", fill="x", expand=True, padx=(0, 4), ipady=3)
        self.new_p_text.insert(0, "非常感谢！！(≧▽≦)/")

        self.btn_add_p = tk.Label(
            add_box,
            text=self._t("phrase_add"),
            fg="#022c22",
            bg=ACCENT_CYAN,
            padx=8,
            pady=3,
            font=("Microsoft YaHei UI", 8, "bold"),
            cursor="hand2",
        )
        self.btn_add_p.pack(side="right")
        self.btn_add_p.bind("<Button-1>", lambda _e: self._add_phrase())

        # Panel 2: Settings Form (pinned Save button at bottom + scrollable fields above)
        self.panel_settings = tk.Frame(self.drawer_body, bg=BG_DARK)

        self.btn_save_cfg = tk.Label(
            self.panel_settings,
            text=self._t("settings_save"),
            fg="#ffffff",
            bg=ACCENT_BLUE,
            pady=7,
            font=("Microsoft YaHei UI", 9, "bold"),
            cursor="hand2",
        )
        self.btn_save_cfg.pack(side="bottom", fill="x", pady=(8, 0))
        self.btn_save_cfg.bind("<Button-1>", lambda _e: self._save_settings_form())

        settings_scroll_wrap = tk.Frame(self.panel_settings, bg=BG_DARK)
        settings_scroll_wrap.pack(side="top", fill="both", expand=True)

        self.settings_canvas = tk.Canvas(
            settings_scroll_wrap,
            bg=BG_DARK,
            highlightthickness=0,
            bd=0,
        )
        self.settings_scrollbar = tk.Scrollbar(
            settings_scroll_wrap,
            orient="vertical",
            command=self.settings_canvas.yview,
        )
        self.settings_canvas.configure(yscrollcommand=self.settings_scrollbar.set)
        self.settings_canvas.pack(side="left", fill="both", expand=True)

        self.settings_container = tk.Frame(self.settings_canvas, bg=BG_DARK)
        self._settings_canvas_win = self.settings_canvas.create_window(
            (0, 0), window=self.settings_container, anchor="nw"
        )
        self.settings_container.bind("<Configure>", self._on_settings_frame_configure)
        self.settings_canvas.bind("<Configure>", self._on_settings_canvas_configure)
        self.settings_canvas.bind("<MouseWheel>", self._on_settings_mousewheel)
        self.settings_container.bind("<MouseWheel>", self._on_settings_mousewheel)

        def make_field(parent: tk.Misc, label_key: str) -> tk.Entry:
            lbl = tk.Label(
                parent, text=self._t(label_key), fg=TEXT_MUTED, bg=BG_DARK, anchor="w", font=("Microsoft YaHei UI", 8)
            )
            lbl.pack(fill="x", pady=(4, 1))
            lbl.bind("<MouseWheel>", self._on_settings_mousewheel)
            self._settings_labels.append((lbl, label_key))
            ent = tk.Entry(
                parent,
                bg=BG_INPUT,
                fg=TEXT_MAIN,
                insertbackground=ACCENT_CYAN,
                relief="flat",
                highlightthickness=1,
                highlightbackground="#334155",
                font=("Microsoft YaHei UI", 9),
            )
            ent.pack(fill="x", ipady=3)
            ent.bind("<Return>", lambda _e: self._save_settings_form())
            ent.bind("<MouseWheel>", self._on_settings_mousewheel)
            return ent

        row_hk = tk.Frame(self.settings_container, bg=BG_DARK)
        row_hk.pack(fill="x", pady=(2, 2))
        col_hk1 = tk.Frame(row_hk, bg=BG_DARK)
        col_hk1.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.ent_hotkey = make_field(col_hk1, "settings_hotkey")

        col_hk2 = tk.Frame(row_hk, bg=BG_DARK)
        col_hk2.pack(side="left", fill="x", expand=True)
        self.ent_opacity = make_field(col_hk2, "settings_opacity")

        self.ent_custom = make_field(self.settings_container, "settings_custom")
        self.ent_music = make_field(self.settings_container, "settings_music")

        tpl_lbl = tk.Label(
            self.settings_container,
            text=self._t("settings_templates"),
            fg=TEXT_MUTED,
            bg=BG_DARK,
            anchor="w",
            font=("Microsoft YaHei UI", 8),
        )
        tpl_lbl.pack(fill="x", pady=(5, 1))
        tpl_lbl.bind("<MouseWheel>", self._on_settings_mousewheel)
        self._settings_labels.append((tpl_lbl, "settings_templates"))

        self.txt_templates = tk.Text(
            self.settings_container,
            height=3,
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            insertbackground=ACCENT_CYAN,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#334155",
            font=("Microsoft YaHei UI", 9),
        )
        self.txt_templates.pack(fill="x")

        row_nums = tk.Frame(self.settings_container, bg=BG_DARK)
        row_nums.pack(fill="x", pady=(2, 2))
        c1 = tk.Frame(row_nums, bg=BG_DARK)
        c1.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.ent_interval = make_field(c1, "settings_interval")

        c2 = tk.Frame(row_nums, bg=BG_DARK)
        c2.pack(side="left", fill="x", expand=True)
        self.ent_hold = make_field(c2, "settings_hold")

        self.ent_afk_msg = make_field(self.settings_container, "settings_afk_msg")

        self.var_hybrid = tk.BooleanVar(value=True)
        self.chk_hyb = tk.Checkbutton(
            self.settings_container,
            text=self._t("settings_hybrid"),
            variable=self.var_hybrid,
            fg=TEXT_MUTED,
            bg=BG_DARK,
            selectcolor=BG_INPUT,
            activebackground=BG_DARK,
            activeforeground=TEXT_MAIN,
            font=("Microsoft YaHei UI", 8),
        )
        self.chk_hyb.pack(anchor="w", pady=(5, 4))
        self.chk_hyb.bind("<MouseWheel>", self._on_settings_mousewheel)

        self._populate_settings_form()
        self._rebuild_phrase_buttons()

    def _on_settings_frame_configure(self, _event: Optional[tk.Event] = None) -> None:
        self.settings_canvas.configure(scrollregion=self.settings_canvas.bbox("all"))
        req_h = self.settings_container.winfo_reqheight()
        vis_h = self.settings_canvas.winfo_height()
        if vis_h > 1 and req_h > vis_h:
            if not self.settings_scrollbar.winfo_ismapped():
                self.settings_scrollbar.pack(side="right", fill="y")
        else:
            if self.settings_scrollbar.winfo_ismapped():
                self.settings_scrollbar.pack_forget()
            self.settings_canvas.yview_moveto(0.0)

    def _on_settings_canvas_configure(self, event: tk.Event) -> None:
        self.settings_canvas.itemconfigure(self._settings_canvas_win, width=event.width)
        self._on_settings_frame_configure()

    def _on_settings_mousewheel(self, event: tk.Event) -> str:
        if self.settings_container.winfo_reqheight() > self.settings_canvas.winfo_height():
            step = -1 if event.delta > 0 else 1
            self.settings_canvas.yview_scroll(step, "units")
        return "break"

    def _position_drawer_under_pill(self) -> None:
        vx, vy, vw, vh = self._get_virtual_screen_bounds()
        dw = 406
        max_h = max(465, min(620, vh - 80))
        if self._active_tab == "settings":
            self.drawer_win.update_idletasks()
            needed = self.settings_container.winfo_reqheight() + 150
            dh = max(465, min(needed, max_h))
        else:
            dh = 465
        px = self.pill_win.winfo_x()
        py = self.pill_win.winfo_y()
        dx = max(vx + 8, min(px, vx + vw - dw - 8))
        dy = py + 44
        if dy + dh > vy + vh - 10:
            dy = max(vy + 10, py - dh - 6)
        self.drawer_win.geometry(f"{dw}x{dh}+{dx}+{dy}")

    def toggle_drawer(self) -> None:
        self._drawer_open = not self._drawer_open
        self.engine.drawer_open = self._drawer_open
        if self._drawer_open:
            self._populate_settings_form()
            self._rebuild_phrase_buttons()
            self._position_drawer_under_pill()
            self.drawer_win.deiconify()
            self.drawer_win.lift()
            self.btn_drawer_toggle.configure(fg="#022c22", bg=ACCENT_CYAN)
        else:
            self.drawer_win.withdraw()
            self.btn_drawer_toggle.configure(fg=TEXT_MUTED, bg=BG_BTN)

    def _switch_tab(self, tab_name: str) -> None:
        self._active_tab = tab_name
        if tab_name == "phrases":
            self.panel_settings.pack_forget()
            self.panel_phrases.pack(fill="both", expand=True)
            self.tab_btn_phrases.configure(fg=ACCENT_CYAN, bg=BG_BTN)
            self.tab_btn_settings.configure(fg=TEXT_MUTED, bg=BG_CARD)
            self._rebuild_phrase_buttons()
            if self._drawer_open:
                self._position_drawer_under_pill()
        else:
            self.panel_phrases.pack_forget()
            self.panel_settings.pack(fill="both", expand=True)
            self.tab_btn_settings.configure(fg=ACCENT_CYAN, bg=BG_BTN)
            self.tab_btn_phrases.configure(fg=TEXT_MUTED, bg=BG_CARD)
            self._populate_settings_form()
            if self._drawer_open:
                self._position_drawer_under_pill()
                self.drawer_win.update_idletasks()
                self._on_settings_frame_configure()

    def _sync_hotkey_status_ui(self, failed_hotkeys: List[str]) -> None:
        self._failed_hotkeys = list(failed_hotkeys)
        hk_label = str(self.engine.config.get("chatHotkey", "Alt+Q"))
        chat_conflict = any(f.upper() == hk_label.upper() for f in failed_hotkeys)
        if chat_conflict:
            self.btn_pill_chat.configure(text=f"⚠ {hk_label}", fg="#451a03", bg=ACCENT_AMBER)
        else:
            self.btn_pill_chat.configure(text=f"💬 {hk_label}", fg="#022c22", bg=ACCENT_CYAN)

        if failed_hotkeys:
            self.hotkey_warn_lbl.configure(
                text=self._t("hotkey_conflict_banner", keys=", ".join(failed_hotkeys))
            )
            if not self.hotkey_warn_lbl.winfo_ismapped():
                self.hotkey_warn_lbl.pack(
                    fill="x", pady=(0, 6), after=self.music_status_lbl
                )
        else:
            if self.hotkey_warn_lbl.winfo_ismapped():
                self.hotkey_warn_lbl.pack_forget()

    def _toggle_language(self) -> None:
        next_lang = "en" if self._lang() == "zh" else "zh"
        self.engine.update_config({"language": next_lang})
        self._apply_language()

    def _apply_language(self) -> None:
        self.btn_drawer_toggle.configure(text=self._t("pill_panel"))
        self.btn_chat_send.configure(text=self._t("chat_send"))
        self.btn_chat_clear.configure(text=self._t("chat_clear"))
        self.lbl_chat_hint.configure(text=self._t("chat_hint"))
        self.btn_t_clear.configure(text=self._t("drawer_clear"))
        self.btn_t_lang.configure(text=self._t("lang_toggle"))
        self.tab_btn_phrases.configure(text=self._t("tab_phrases"))
        self.tab_btn_settings.configure(text=self._t("tab_settings"))
        self.btn_add_p.configure(text=self._t("phrase_add"))
        for lbl, key in self._settings_labels:
            lbl.configure(text=self._t(key))
        self.chk_hyb.configure(text=self._t("settings_hybrid"))
        self.btn_save_cfg.configure(text=self._t("settings_save"), bg=ACCENT_BLUE)
        self._sync_hotkey_status_ui(self._failed_hotkeys)
        self._rebuild_phrase_buttons()
        self._ui_cache.clear()
        self._refresh_ui_once()

    def _on_phrases_frame_configure(self, _event: Optional[tk.Event] = None) -> None:
        self.phrases_canvas.configure(scrollregion=self.phrases_canvas.bbox("all"))
        req_h = self.phrases_container.winfo_reqheight()
        vis_h = self.phrases_canvas.winfo_height()
        if vis_h > 1 and req_h > vis_h:
            if not self.phrases_scrollbar.winfo_ismapped():
                self.phrases_scrollbar.pack(side="right", fill="y")
        else:
            if self.phrases_scrollbar.winfo_ismapped():
                self.phrases_scrollbar.pack_forget()
            self.phrases_canvas.yview_moveto(0.0)

    def _on_phrases_canvas_configure(self, event: tk.Event) -> None:
        self.phrases_canvas.itemconfigure(self._phrases_canvas_win, width=event.width)
        self._on_phrases_frame_configure()

    def _on_phrases_mousewheel(self, event: tk.Event) -> str:
        if self.phrases_container.winfo_reqheight() > self.phrases_canvas.winfo_height():
            step = -1 if event.delta > 0 else 1
            self.phrases_canvas.yview_scroll(step, "units")
        return "break"

    def _rebuild_phrase_buttons(self) -> None:
        for child in self.phrases_container.winfo_children():
            child.destroy()

        phrases = self.engine.config.get("quickPhrases", [])
        for idx, item in enumerate(phrases):
            row = idx // 2
            col = idx % 2
            cell = tk.Frame(
                self.phrases_container,
                bg=BG_BTN,
                padx=7,
                pady=5,
                highlightthickness=1,
                highlightbackground=BORDER_SUBTLE,
            )
            cell.grid(row=row, column=col, sticky="nsew", padx=3, pady=3)
            self.phrases_container.grid_columnconfigure(col, weight=1, uniform="phrases")

            hk_prefix = f"[{idx + 1}] " if idx < 8 else ""
            title_lbl = tk.Label(
                cell,
                text=hk_prefix + item.get("label", self._t("phrase_default_label")),
                fg="#e0f2fe",
                bg=BG_BTN,
                anchor="w",
                font=("Microsoft YaHei UI", 8, "bold"),
                cursor="hand2",
            )
            title_lbl.pack(fill="x", padx=(0, 56))

            sub_txt = item.get("text", "")
            short_sub = sub_txt if len(sub_txt) <= 18 else sub_txt[:17] + "…"
            body_lbl = tk.Label(
                cell,
                text=short_sub,
                fg=TEXT_MUTED,
                bg=BG_BTN,
                anchor="w",
                font=("Microsoft YaHei UI", 8),
                cursor="hand2",
            )
            body_lbl.pack(fill="x")

            del_btn = tk.Label(
                cell,
                text="×",
                fg=TEXT_DIM,
                bg=BG_BTN,
                font=("Segoe UI", 9, "bold"),
                cursor="hand2",
            )
            del_btn.place(relx=1.0, rely=0.0, anchor="ne")
            edit_btn = tk.Label(cell, text=self._t("phrase_edit"), fg=ACCENT_CYAN, bg=BG_BTN,
                                font=("Microsoft YaHei UI", 8), cursor="hand2")
            edit_btn.place(relx=1.0, x=-20, rely=0.0, anchor="ne")
            edit_btn.bind("<Button-1>", lambda _e, i=idx: self._edit_phrase(i))

            pid = item.get("id", "")
            msg_text = item.get("text", "")
            for w in (cell, title_lbl, body_lbl):
                w.bind("<Button-1>", lambda _e, m=msg_text: self.engine.send_chat_message(m))
                w.bind("<MouseWheel>", self._on_phrases_mousewheel)
            del_btn.bind("<Button-1>", lambda _e, i=pid: self._delete_phrase(i))
            del_btn.bind("<MouseWheel>", self._on_phrases_mousewheel)
            edit_btn.bind("<MouseWheel>", self._on_phrases_mousewheel)
        self.phrases_container.update_idletasks()
        self._on_phrases_frame_configure()

    def _edit_phrase(self, index: int) -> None:
        phrases_snapshot = self.engine.config.get("quickPhrases", [])
        if not (0 <= index < len(phrases_snapshot)):
            return
        original = phrases_snapshot[index]
        phrase_id = original.get("id")

        dialog = tk.Toplevel(self.drawer_win, bg=BG_DARK, padx=16, pady=12)
        dialog.title(self._t("edit_dialog_title") + (f" · Alt+{index + 1}" if index < 8 else ""))
        dialog.transient(self.drawer_win)
        dialog.attributes("-topmost", True)

        tk.Label(dialog, text=self._t("edit_field_label"), fg=TEXT_MUTED, bg=BG_DARK).pack(anchor="w")
        label_field = tk.Entry(
            dialog,
            width=40,
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            insertbackground=ACCENT_CYAN,
            font=("Microsoft YaHei UI", 10),
        )
        label_field.insert(0, str(original.get("label", "")))
        label_field.pack(fill="x", ipady=5, pady=(4, 10))

        msg_header = tk.Frame(dialog, bg=BG_DARK)
        msg_header.pack(fill="x")
        tk.Label(msg_header, text=self._t("edit_field_text"), fg=TEXT_MUTED, bg=BG_DARK).pack(
            side="left"
        )
        counter_lbl = tk.Label(msg_header, text="0/144", fg=TEXT_DIM, bg=BG_DARK, font=("Consolas", 9))
        counter_lbl.pack(side="right")

        text_field = tk.Text(
            dialog,
            width=40,
            height=3,
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            insertbackground=ACCENT_CYAN,
            font=("Microsoft YaHei UI", 10),
            wrap="word",
        )
        text_field.insert("1.0", str(original.get("text", "")))
        text_field.pack(fill="x", pady=(4, 10))

        def sync_counter(_event: Optional[tk.Event] = None) -> None:
            raw = text_field.get("1.0", "end-1c")
            if len(raw) > 144:
                text_field.delete("1.0", tk.END)
                text_field.insert("1.0", raw[:144])
                raw = raw[:144]
            counter_lbl.configure(
                text=f"{len(raw)}/144",
                fg=ACCENT_AMBER if len(raw) > 125 else TEXT_DIM,
            )

        text_field.bind("<KeyRelease>", sync_counter)
        sync_counter()

        def save(_event: Optional[tk.Event] = None) -> str:
            label = label_field.get().strip()
            text = text_field.get("1.0", "end-1c").strip()
            if not label or not text:
                messagebox.showwarning(
                    self._t("edit_dialog_title"),
                    self._t("edit_empty_error"),
                    parent=dialog,
                )
                return "break"
            if len(text) > 144:
                text = text[:144]
            phrases = list(self.engine.config.get("quickPhrases", []))
            target_idx = next(
                (i for i, p in enumerate(phrases) if phrase_id and p.get("id") == phrase_id),
                index if 0 <= index < len(phrases) else None,
            )
            if target_idx is not None:
                phrases[target_idx] = dict(phrases[target_idx], label=label, text=text)
                self.engine.update_config({"quickPhrases": phrases})
                self._rebuild_phrase_buttons()
            dialog.destroy()
            return "break"

        tk.Button(dialog, text=self._t("btn_save"), command=save, bg=ACCENT_BLUE, fg="white",
                  width=9).pack(side="right")
        tk.Button(dialog, text=self._t("btn_cancel"), command=dialog.destroy, bg=BG_BTN,
                  fg=TEXT_MAIN, width=9).pack(side="right", padx=8)
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        label_field.bind("<Return>", save)
        text_field.bind("<Return>", save)
        text_field.bind("<Shift-Return>", lambda _e: None)
        dialog.update_idletasks()
        vx, vy, vw, vh = self._get_virtual_screen_bounds()
        x = max(vx, min(self.drawer_win.winfo_x(), vx + vw - dialog.winfo_reqwidth() - 16))
        y = max(vy + 30, min(self.drawer_win.winfo_y(), vy + vh - dialog.winfo_reqheight() - 50))
        dialog.geometry(f"+{x}+{y}")
        dialog.grab_set()
        label_field.focus_force()

    def _add_phrase(self) -> None:
        lbl = self.new_p_label.get().strip()
        txt = self.new_p_text.get().strip()
        if not lbl or not txt:
            return
        phrases = list(self.engine.config.get("quickPhrases", []))
        phrases.append({"id": f"p_{os.urandom(3).hex()}", "category": "互动", "label": lbl, "text": txt})
        self.engine.update_config({"quickPhrases": phrases})
        self.new_p_label.delete(0, tk.END)
        self.new_p_text.delete(0, tk.END)
        self._rebuild_phrase_buttons()
        self.phrases_canvas.yview_moveto(1.0)

    def _delete_phrase(self, phrase_id: str) -> None:
        phrases = [p for p in self.engine.config.get("quickPhrases", []) if p.get("id") != phrase_id]
        self.engine.update_config({"quickPhrases": phrases})
        self._rebuild_phrase_buttons()

    def _populate_settings_form(self) -> None:
        cfg = self.engine.config
        for ent, val in (
            (self.ent_hotkey, str(cfg.get("chatHotkey", "Alt+Q"))),
            (self.ent_opacity, str(cfg.get("overlayOpacity", 0.90))),
            (self.ent_custom, str(cfg.get("customStatus", ""))),
            (self.ent_music, str(cfg.get("manualMusic", ""))),
            (self.ent_interval, str(cfg.get("tickerIntervalSeconds", 6))),
            (self.ent_hold, str(cfg.get("chatHoldSeconds", 12))),
            (self.ent_afk_msg, str(cfg.get("afkMessage", ""))),
        ):
            ent.delete(0, tk.END)
            ent.insert(0, val)

        self.txt_templates.delete("1.0", tk.END)
        self.txt_templates.insert("1.0", "\n".join(cfg.get("templates", [])))
        self.var_hybrid.set(bool(cfg.get("hybridOverlay", True)))

    def _save_settings_form(self) -> None:
        hk_raw = self.ent_hotkey.get().strip() or "Alt+Q"
        try:
            parse_hotkey_spec(hk_raw)
        except ValueError as err:
            messagebox.showwarning(
                self._t("warn_hotkey_format_title"),
                self._t("warn_hotkey_format_body", err=err),
            )
            return

        try:
            opacity = max(0.55, min(1.0, float(self.ent_opacity.get().strip() or "0.9")))
        except ValueError:
            opacity = 0.90

        try:
            interval = max(4, int(float(self.ent_interval.get().strip() or "6")))
        except ValueError:
            interval = 6

        try:
            hold_sec = max(4, int(float(self.ent_hold.get().strip() or "12")))
        except ValueError:
            hold_sec = 12

        tpls = [
            line.strip()
            for line in self.txt_templates.get("1.0", tk.END).splitlines()
            if line.strip()
        ]

        self.engine.update_config(
            {
                "chatHotkey": hk_raw,
                "overlayOpacity": round(opacity, 2),
                "customStatus": self.ent_custom.get().strip(),
                "manualMusic": self.ent_music.get().strip(),
                "templates": tpls,
                "tickerIntervalSeconds": interval,
                "chatHoldSeconds": hold_sec,
                "afkMessage": self.ent_afk_msg.get().strip(),
                "hybridOverlay": bool(self.var_hybrid.get()),
            }
        )
        failed_hotkeys = self.hotkeys.reload(
            chat_hotkey=hk_raw,
            phrase_hotkeys=bool(self.engine.config.get("phraseHotkeysEnabled", True)),
        )
        self._sync_hotkey_status_ui(failed_hotkeys)
        self._apply_opacity()
        if failed_hotkeys:
            messagebox.showwarning(
                self._t("warn_hotkey_conflict_title"),
                self._t("warn_hotkey_conflict_body", keys=", ".join(failed_hotkeys)),
                parent=self.drawer_win,
            )
        self.btn_save_cfg.configure(text=self._t("settings_saved"), bg=ACCENT_GREEN)
        self.root.after(
            1400, lambda: self.btn_save_cfg.configure(text=self._t("settings_save"), bg=ACCENT_BLUE)
        )

    def _apply_opacity(self) -> None:
        alpha = float(self.engine.config.get("overlayOpacity", 0.90))
        self.pill_win.attributes("-alpha", alpha)
        self.drawer_win.attributes("-alpha", min(0.96, alpha + 0.04))
        self.chat_win.attributes("-alpha", min(0.96, alpha + 0.04))

    def _toggle_ticker(self) -> None:
        self.engine.update_config({"tickerEnabled": not self.engine.config.get("tickerEnabled")})

    def _toggle_afk(self) -> None:
        self.engine.update_config({"afkEnabled": not self.engine.config.get("afkEnabled")})

    def _toggle_sfx(self) -> None:
        self.engine.update_config(
            {"notifySoundOnChat": not self.engine.config.get("notifySoundOnChat", True)}
        )

    # ------------------------------------------------------------------
    # 4. Hotkey Dispatch & Live UI Sync Loop
    # ------------------------------------------------------------------
    def _dispatch_hotkey_from_thread(self, hk_id: int) -> None:
        self.root.after(0, lambda: self._handle_hotkey(hk_id))

    def _handle_hotkey(self, hk_id: int) -> None:
        if hk_id == HOTKEY_ID_CHAT:
            self.toggle_chat_bar()
        elif hk_id == HOTKEY_ID_TICKER:
            self._toggle_ticker()
        elif hk_id == HOTKEY_ID_AFK:
            self._toggle_afk()
        elif HOTKEY_ID_PHRASE_BASE < hk_id <= HOTKEY_ID_PHRASE_BASE + 8:
            idx = hk_id - HOTKEY_ID_PHRASE_BASE - 1
            phrases = self.engine.config.get("quickPhrases", [])
            if 0 <= idx < len(phrases):
                self.engine.send_chat_message(phrases[idx]["text"], immediate=True)

    def _update_widget(self, widget: tk.Widget, **options: Any) -> None:
        if self._ui_cache.get(widget) != options:
            widget.configure(**options)
            self._ui_cache[widget] = options

    def _refresh_ui_once(self) -> None:
        st = self.engine.get_state()
        cfg = st["config"]
        rt = st["runtime"]

        # Update Mini Status Pill
        if cfg.get("afkEnabled"):
            self._update_widget(self.pill_dot, fg=ACCENT_AMBER)
        elif cfg.get("tickerEnabled"):
            self._update_widget(self.pill_dot, fg=ACCENT_GREEN)
        else:
            self._update_widget(self.pill_dot, fg=TEXT_DIM)

        bubble_one_line = (rt.get("currentBubble") or "").replace("\n", " · ").strip()
        if not bubble_one_line:
            bubble_one_line = self._t("pill_idle_hint", hotkey=cfg.get("chatHotkey", "Alt+Q"))
        if len(bubble_one_line) > 25:
            bubble_one_line = bubble_one_line[:24] + "…"
        self._update_widget(self.pill_text, text=bubble_one_line)

        # Update Drawer buttons if open
        if self._drawer_open:
            self._update_widget(
                self.btn_t_ticker,
                text=self._t("drawer_ticker_on") if cfg.get("tickerEnabled") else self._t("drawer_ticker_off"),
                fg="#022c22" if cfg.get("tickerEnabled") else TEXT_MUTED,
                bg=ACCENT_GREEN if cfg.get("tickerEnabled") else BG_BTN,
            )
            self._update_widget(
                self.btn_t_afk,
                text=self._t("drawer_afk_on") if cfg.get("afkEnabled") else self._t("drawer_afk_off"),
                fg="#022c22" if cfg.get("afkEnabled") else TEXT_MUTED,
                bg=ACCENT_AMBER if cfg.get("afkEnabled") else BG_BTN,
            )
            self._update_widget(
                self.btn_t_sfx,
                text=self._t("drawer_sfx_on") if cfg.get("notifySoundOnChat") else self._t("drawer_sfx_off"),
                fg=TEXT_MAIN if cfg.get("notifySoundOnChat") else TEXT_DIM,
            )
            music_now = rt.get("detectedMusic") or cfg.get("manualMusic") or self._t("music_none")
            self._update_widget(self.music_status_lbl, text=f"🎵 {music_now}")

    def _refresh_ui_loop(self) -> None:
        self._refresh_ui_once()

        # Keep topmost asserted gently so borderless games don't cover the pill
        try:
            self.pill_win.attributes("-topmost", True)
        except Exception:
            pass

        self.root.after(700, self._refresh_ui_loop)

    def run(self) -> None:
        self.root.mainloop()

    def quit(self) -> None:
        try:
            self.hotkeys.stop()
        except Exception:
            pass
        try:
            self.engine.stop()
        except Exception:
            pass
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
            pass
        if sys.platform == "win32" and isinstance(self._mutex_handle, int) and self._mutex_handle > 0:
            try:
                ctypes.windll.kernel32.CloseHandle(self._mutex_handle)
            except Exception:
                pass
            self._mutex_handle = None


def acquire_single_instance_mutex() -> Optional[Any]:
    if sys.platform != "win32":
        return True
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.CreateMutexW(None, False, "Local\\VRCMuteBoxOverlaySingleInstance")
    if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
        if handle:
            kernel32.CloseHandle(handle)
        return None
    return handle


def run_overlay(engine: MuteBoxEngine) -> int:
    mutex = acquire_single_instance_mutex()
    if mutex is None:
        hk_label = str(engine.config.get("chatHotkey", "Alt+Q"))
        lang = normalize_lang(engine.config.get("language", "zh"))
        engine.stop()
        enable_high_dpi()
        tmp = tk.Tk()
        tmp.withdraw()
        messagebox.showinfo(
            t(lang, "already_running_title"),
            t(lang, "already_running_body", hotkey=hk_label),
        )
        tmp.destroy()
        return 0

    engine.start()
    app = MuteBoxOverlayApp(engine)
    app._mutex_handle = mutex
    app.run()
    return 0
