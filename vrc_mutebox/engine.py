"""
VRC-MuteBox Core Engine — Rate-Limited Chatbox Dispatcher, Priority Chat Hold & Status Ticker
"""
from __future__ import annotations

import datetime
import json
import os
import tempfile
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from .i18n import SUPPORTED_LANGUAGES
from .osc import VRCOSCClient, sanitize_vrc_chatbox_text
from .sensors import detect_playing_music, detect_safe_foreground_status, shutdown_music_sensors

VERSION = "2.2.1"

# Minimum seconds between /chatbox/input sends to respect VRChat's official spam filter
MIN_OSC_INTERVAL_SEC = 1.65

DEFAULT_QUICK_PHRASES: List[Dict[str, str]] = [
    {"id": "p1", "category": "打招呼", "label": "👋 晚上好", "text": "晚上好呀！(≧▽≦)/"},
    {"id": "p2", "category": "打招呼", "label": "📝 无麦打字中", "text": "我是无麦党，正在打字回复请稍等~ 📝"},
    {"id": "p3", "category": "互动", "label": "✨ 夸夸模型", "text": "你的模型改得超好看！！✨"},
    {"id": "p4", "category": "互动", "label": "📸 求拍合照", "text": "可以一起拍张合照吗？📸(*´∀`)~♥"},
    {"id": "p5", "category": "互动", "label": "⭕ 点头同意", "text": "（疯狂点头！）嗯嗯没问题！(๑•̀ㅂ•́)و✧"},
    {"id": "p6", "category": "状态", "label": "🍵 暂离倒水", "text": "去倒杯水马上回来~ 🍵"},
    {"id": "p7", "category": "状态", "label": "🔋 设备没电", "text": "头显/追踪器快没电啦，我去插个线 🔋"},
    {"id": "p8", "category": "状态", "label": "🌙 准备晚安", "text": "今天玩得很开心，准备下线睡觉啦，晚安~ 🌙"},
]

DEFAULT_CONFIG: Dict[str, Any] = {
    "oscHost": "127.0.0.1",
    "oscPort": 9000,
    "notifySoundOnChat": True,
    "chatHoldSeconds": 12,
    "hybridOverlay": True,
    "tickerEnabled": True,
    "tickerIntervalSeconds": 6,
    "templates": [
        "💬 {custom} | 🕒 {time}",
        "🎵 {music}",
        "{focus} | 🕒 {time}",
    ],
    "customStatus": "无麦安静听大家聊天中 (´・ω・`)",
    "manualMusic": "",
    "afkEnabled": False,
    "afkMessage": "💤 AFK 暂离挂机中（已离开 {afk_duration}）",
    "afkAvatarParam": "AFK",
    "syncAfkAvatarParam": False,
    "chatHotkey": "Alt+Q",
    "phraseHotkeysEnabled": True,
    "overlayOpacity": 0.90,
    "pillX": None,
    "pillY": 28,
    "language": "zh",
    "quickPhrases": DEFAULT_QUICK_PHRASES,
}


class MuteBoxEngine:
    """Coordinates manual Mute chat messages, typing indicators, AFK state, and background tickers."""

    def __init__(self, config_path: Optional[str] = None, auto_start_thread: bool = True) -> None:
        self._lock = threading.RLock()
        self.config_path = config_path
        self.config: Dict[str, Any] = json.loads(json.dumps(DEFAULT_CONFIG))
        if config_path and os.path.isfile(config_path):
            self._load_config_file(config_path)

        self.osc = VRCOSCClient(self.config["oscHost"], int(self.config["oscPort"]))

        # Runtime state
        self.last_osc_send_ts: float = 0.0
        self.chat_hold_until_ts: float = 0.0
        self.active_chat_message: str = ""
        self.current_bubble_text: str = ""
        self.is_typing: bool = False
        self.typing_expire_ts: float = 0.0
        self.afk_started_ts: Optional[float] = (
            time.time() if self.config.get("afkEnabled") else None
        )
        self.template_cursor: int = 0
        self.last_ticker_ts: float = 0.0
        self.detected_music: Optional[str] = None
        self.detected_focus: str = "🥽 VRChat 在线"

        self.history: List[Dict[str, Any]] = []
        self.osc_logs: List[Dict[str, Any]] = []
        self._pending_chat: Optional[Tuple[str, bool, bool]] = None

        self.drawer_open = False
        self._web_watch_until = 0.0
        self._typing_sent_at = 0.0
        self._stop_event = threading.Event()
        self._worker: Optional[threading.Thread] = None
        if auto_start_thread:
            self.start()

    def _load_config_file(self, path: str) -> None:
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                for k, v in loaded.items():
                    if k in DEFAULT_CONFIG:
                        self.config[k] = v
        except Exception:
            pass

    def save_config(self) -> None:
        if not self.config_path:
            return
        tmp_path: Optional[str] = None
        try:
            abs_path = os.path.abspath(self.config_path)
            parent_dir = os.path.dirname(abs_path)
            os.makedirs(parent_dir, exist_ok=True)
            fd, tmp_path = tempfile.mkstemp(
                prefix=".mutebox_cfg_", suffix=".tmp", dir=parent_dir
            )
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, abs_path)
            tmp_path = None
        except Exception:
            if tmp_path:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    def start(self) -> None:
        if self._worker and self._worker.is_alive():
            return
        self._stop_event.clear()
        self._worker = threading.Thread(target=self._loop, name="MuteBoxTicker", daemon=True)
        self._worker.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._worker and self._worker.is_alive():
            self._worker.join(timeout=1.5)
        shutdown_music_sensors()
        self.osc.close()

    def _record_osc_log(self, address: str, summary: str, packet_len: int) -> None:
        entry = {
            "time": datetime.datetime.now().strftime("%H:%M:%S"),
            "address": address,
            "summary": summary,
            "bytes": packet_len,
        }
        self.osc_logs.insert(0, entry)
        if len(self.osc_logs) > 30:
            self.osc_logs.pop()

    def _format_afk_duration(self, now_ts: float) -> str:
        if not self.afk_started_ts:
            return "0m"
        elapsed = max(0, int(now_ts - self.afk_started_ts))
        mins, secs = divmod(elapsed, 60)
        if mins >= 60:
            hrs, rem_m = divmod(mins, 60)
            return f"{hrs}h{rem_m}m"
        if mins > 0:
            return f"{mins}m"
        return f"{secs}s"

    def render_template(self, template_str: str, now_ts: Optional[float] = None) -> str:
        ts = now_ts if now_ts is not None else time.time()
        now_str = datetime.datetime.fromtimestamp(ts).strftime("%H:%M")
        music = (
            self.config.get("manualMusic", "").strip()
            or self.detected_music
            or "暂无播放音乐"
        )
        mapping = {
            "time": now_str,
            "music": music,
            "focus": self.detected_focus,
            "custom": self.config.get("customStatus", "").strip() or "在线",
            "afk_duration": self._format_afk_duration(ts),
        }
        out = template_str
        for key, val in mapping.items():
            out = out.replace("{" + key + "}", val)
        return sanitize_vrc_chatbox_text(out.strip())

    def set_typing(self, active: bool) -> Dict[str, Any]:
        with self._lock:
            now = time.time()
            self.typing_expire_ts = (now + 4.5) if active else 0.0
            # Refresh the local timeout on every edit, but only heartbeat over OSC.
            stamp = time.monotonic()
            if active == self.is_typing and (not active or stamp - self._typing_sent_at < 2):
                return {"ok": True, "isTyping": self.is_typing}
            pkt = self.osc.send_typing(bool(active))
            self.is_typing = bool(active)
            self._typing_sent_at = stamp
            self._record_osc_log("/chatbox/typing", f"typing={self.is_typing}", len(pkt))
            return {"ok": True, "isTyping": self.is_typing}

    def _dispatch_chat_now(
        self,
        clean_msg: str,
        use_notify: bool,
        immediate: bool,
        now: float,
    ) -> Tuple[str, bytes]:
        outgoing = clean_msg
        if self.config.get("tickerEnabled") and self.config.get("hybridOverlay"):
            status_line = self._build_current_status_line(now, advance_cursor=False)
            if status_line:
                outgoing = f"{clean_msg}\n{status_line}"

        final_text, pkt = self.osc.send_chatbox(
            outgoing, immediate=immediate, notify=use_notify
        )
        self.last_osc_send_ts = now
        self.current_bubble_text = final_text

        self.history.insert(
            0,
            {
                "time": datetime.datetime.now().strftime("%H:%M:%S"),
                "text": clean_msg,
            },
        )
        if len(self.history) > 25:
            self.history.pop()

        self._record_osc_log(
            "/chatbox/input",
            f"{final_text!r} (notify={use_notify})",
            len(pkt),
        )
        return final_text, pkt

    def send_chat_message(
        self,
        text: str,
        notify: Optional[bool] = None,
        immediate: bool = True,
    ) -> Dict[str, Any]:
        clean_msg = text.strip()
        if not clean_msg:
            return self.clear_bubble()

        with self._lock:
            now = time.time()
            use_notify = (
                bool(self.config.get("notifySoundOnChat", True))
                if notify is None
                else bool(notify)
            )
            hold_sec = max(3, int(self.config.get("chatHoldSeconds", 12)))
            self.active_chat_message = clean_msg
            self.chat_hold_until_ts = now + hold_sec

            # Turn off typing bubble once message is sent
            if self.is_typing:
                self.is_typing = False
                self.typing_expire_ts = 0.0
                self._typing_sent_at = time.monotonic()
                self.osc.send_typing(False)

            elapsed = now - self.last_osc_send_ts
            if self.last_osc_send_ts > 0.0 and elapsed < MIN_OSC_INTERVAL_SEC:
                self._pending_chat = (clean_msg, use_notify, immediate)
                preview = clean_msg
                if self.config.get("tickerEnabled") and self.config.get("hybridOverlay"):
                    status_line = self._build_current_status_line(now, advance_cursor=False)
                    if status_line:
                        preview = f"{clean_msg}\n{status_line}"
                return {
                    "ok": True,
                    "queued": True,
                    "sentText": sanitize_vrc_chatbox_text(preview),
                    "holdSeconds": hold_sec,
                    "retryAfter": round(MIN_OSC_INTERVAL_SEC - elapsed, 2),
                }

            self._pending_chat = None
            final_text, _pkt = self._dispatch_chat_now(clean_msg, use_notify, immediate, now)
            return {
                "ok": True,
                "queued": False,
                "sentText": final_text,
                "holdSeconds": hold_sec,
            }

    def clear_bubble(self) -> Dict[str, Any]:
        with self._lock:
            self._pending_chat = None
            self.active_chat_message = ""
            self.chat_hold_until_ts = 0.0
            self.current_bubble_text = ""
            pkt = self.osc.clear_chatbox()
            self.last_osc_send_ts = time.time()
            self._record_osc_log("/chatbox/input", "'' (clear)", len(pkt))
            return {"ok": True}

    def trigger_avatar_param(self, name: str, value: Any) -> Dict[str, Any]:
        with self._lock:
            pkt = self.osc.send_avatar_parameter(name, value)
            self._record_osc_log(f"/avatar/parameters/{name}", f"val={value!r}", len(pkt))
            return {"ok": True, "param": name, "value": value}

    @staticmethod
    def _validate_config_patch(patch: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(patch, dict):
            raise ValueError("Config patch must be a JSON object")

        cleaned: Dict[str, Any] = {}
        bool_keys = {
            "notifySoundOnChat",
            "hybridOverlay",
            "tickerEnabled",
            "afkEnabled",
            "syncAfkAvatarParam",
            "phraseHotkeysEnabled",
        }
        str_keys = {
            "oscHost",
            "customStatus",
            "manualMusic",
            "afkMessage",
            "afkAvatarParam",
            "chatHotkey",
        }

        for key, val in patch.items():
            if key not in DEFAULT_CONFIG:
                continue
            if key in bool_keys:
                if not isinstance(val, bool):
                    raise ValueError(f"Field '{key}' must be a boolean")
                cleaned[key] = val
            elif key in str_keys:
                if not isinstance(val, str):
                    raise ValueError(f"Field '{key}' must be a string")
                cleaned[key] = val
            elif key == "oscPort":
                if isinstance(val, bool) or not isinstance(val, (int, float, str)):
                    raise ValueError("Field 'oscPort' must be an integer between 1 and 65535")
                try:
                    port = int(val)
                except (TypeError, ValueError) as exc:
                    raise ValueError("Field 'oscPort' must be an integer between 1 and 65535") from exc
                if not (1 <= port <= 65535):
                    raise ValueError("Field 'oscPort' must be between 1 and 65535")
                cleaned[key] = port
            elif key in ("chatHoldSeconds", "tickerIntervalSeconds"):
                if isinstance(val, bool) or not isinstance(val, (int, float, str)):
                    raise ValueError(f"Field '{key}' must be a number")
                try:
                    num = int(float(val))
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"Field '{key}' must be a number") from exc
                cleaned[key] = max(3, num)
            elif key == "overlayOpacity":
                if isinstance(val, bool) or not isinstance(val, (int, float, str)):
                    raise ValueError("Field 'overlayOpacity' must be a number")
                try:
                    alpha = float(val)
                except (TypeError, ValueError) as exc:
                    raise ValueError("Field 'overlayOpacity' must be a number") from exc
                cleaned[key] = round(max(0.3, min(1.0, alpha)), 2)
            elif key == "pillX":
                if val is None:
                    cleaned[key] = None
                elif isinstance(val, bool) or not isinstance(val, int):
                    raise ValueError("Field 'pillX' must be an integer or null")
                else:
                    cleaned[key] = val
            elif key == "pillY":
                if isinstance(val, bool) or not isinstance(val, int):
                    raise ValueError("Field 'pillY' must be an integer")
                cleaned[key] = val
            elif key == "language":
                if not isinstance(val, str) or val.lower() not in SUPPORTED_LANGUAGES:
                    raise ValueError("Field 'language' must be 'zh', 'en', or 'ja'")
                cleaned[key] = val.lower()
            elif key == "templates":
                if not isinstance(val, list) or not all(isinstance(t, str) for t in val):
                    raise ValueError("Field 'templates' must be a list of strings")
                cleaned[key] = val
            elif key == "quickPhrases":
                if not isinstance(val, list):
                    raise ValueError("Field 'quickPhrases' must be a list")
                normalized_phrases: List[Dict[str, str]] = []
                for idx, item in enumerate(val):
                    if not isinstance(item, dict):
                        raise ValueError("Each quick phrase must be an object")
                    label = item.get("label")
                    text = item.get("text")
                    if not isinstance(label, str) or not isinstance(text, str):
                        raise ValueError("Quick phrase 'label' and 'text' must be strings")
                    normalized_phrases.append(
                        {
                            "id": str(item.get("id") or f"p_{idx + 1}"),
                            "category": str(item.get("category") or "互动"),
                            "label": label,
                            "text": text,
                        }
                    )
                cleaned[key] = normalized_phrases
            else:
                cleaned[key] = val
        return cleaned

    def update_config(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        validated = self._validate_config_patch(patch)
        with self._lock:
            prev_afk = bool(self.config.get("afkEnabled"))
            for key, val in validated.items():
                self.config[key] = val

            self.osc.update_target(
                str(self.config.get("oscHost", "127.0.0.1")),
                int(self.config.get("oscPort", 9000)),
            )

            now_afk = bool(self.config.get("afkEnabled"))
            if now_afk and not prev_afk:
                self.afk_started_ts = time.time()
                self.last_ticker_ts = 0.0
                if self.config.get("syncAfkAvatarParam") and self.config.get("afkAvatarParam"):
                    self.trigger_avatar_param(self.config["afkAvatarParam"], True)
            elif not now_afk and prev_afk:
                self.afk_started_ts = None
                self.last_ticker_ts = 0.0
                if self.config.get("syncAfkAvatarParam") and self.config.get("afkAvatarParam"):
                    self.trigger_avatar_param(self.config["afkAvatarParam"], False)

            refresh_keys = {"tickerEnabled", "customStatus", "manualMusic", "templates", "afkMessage"}
            if any(k in validated for k in refresh_keys):
                self.last_ticker_ts = 0.0

            self.save_config()
            return self.get_state()

    def _build_current_status_line(self, now_ts: float, advance_cursor: bool = True) -> str:
        if self.config.get("afkEnabled"):
            return self.render_template(
                self.config.get("afkMessage", DEFAULT_CONFIG["afkMessage"]), now_ts
            )

        templates = [
            t.strip() for t in self.config.get("templates", []) if isinstance(t, str) and t.strip()
        ]
        if not templates:
            return ""

        # Skip {music}-only template automatically if no music is currently playing
        has_real_music = bool(
            self.config.get("manualMusic", "").strip() or self.detected_music
        )

        selected = ""
        for _ in range(len(templates)):
            idx = self.template_cursor % len(templates)
            cand = templates[idx]
            if advance_cursor:
                self.template_cursor = (idx + 1) % len(templates)
            if "{music}" in cand and not has_real_music and len(templates) > 1:
                if not advance_cursor:
                    self.template_cursor = (idx + 1) % len(templates)
                continue
            selected = cand
            break

        return self.render_template(selected or templates[0], now_ts)

    def tick_once(self, now_ts: Optional[float] = None) -> Optional[str]:
        """Single scheduler step (callable deterministically in unit tests or background loop)."""
        with self._lock:
            now = now_ts if now_ts is not None else time.time()

            # Auto-expire typing indicator if user paused typing
            if self.is_typing and now >= self.typing_expire_ts:
                self.is_typing = False
                pkt = self.osc.send_typing(False)
                self._record_osc_log("/chatbox/typing", "typing=False (idle)", len(pkt))

            # Flush rate-limited manual chat message as soon as cooldown allows
            if self._pending_chat is not None:
                if now - self.last_osc_send_ts < MIN_OSC_INTERVAL_SEC:
                    return None
                clean_msg, use_notify, immediate = self._pending_chat
                self._pending_chat = None
                final_text, _pkt = self._dispatch_chat_now(clean_msg, use_notify, immediate, now)
                return final_text

            # Clear expired chat hold message
            if self.active_chat_message and now >= self.chat_hold_until_ts:
                self.active_chat_message = ""

            # Check if background ticker or AFK status should fire
            should_tick = bool(self.config.get("tickerEnabled") or self.config.get("afkEnabled"))
            if not should_tick:
                return None

            # Respect chat priority hold when not in hybrid overlay mode
            if self.active_chat_message and not self.config.get("hybridOverlay"):
                return None

            interval = max(3.0, float(self.config.get("tickerIntervalSeconds", 6)))
            if now - self.last_ticker_ts < interval:
                return None
            if now - self.last_osc_send_ts < MIN_OSC_INTERVAL_SEC:
                return None

            status_line = self._build_current_status_line(now, advance_cursor=True)
            if not status_line:
                return None

            outgoing = (
                f"{self.active_chat_message}\n{status_line}"
                if (self.active_chat_message and self.config.get("hybridOverlay"))
                else status_line
            )

            # Silent send (notify=False) so status tickers NEVER spam notification sounds in VRChat!
            final_text, pkt = self.osc.send_chatbox(outgoing, immediate=True, notify=False)
            self.last_ticker_ts = now
            self.last_osc_send_ts = now
            self.current_bubble_text = final_text
            self._record_osc_log("/chatbox/input", f"[Ticker] {final_text!r}", len(pkt))
            return final_text

    def watch_web_sensors(self) -> None:
        # The browser displays both sensors even with the ticker disabled.
        with self._lock:
            self._web_watch_until = time.monotonic() + 5

    def _sensor_demand(self, stamp: float) -> Tuple[bool, bool]:
        with self._lock:
            web = stamp < self._web_watch_until
            cfg = self.config
            templates = []
            if cfg.get("afkEnabled"):
                templates = [cfg.get("afkMessage")]
            elif cfg.get("tickerEnabled"):
                templates = cfg.get("templates") or []
            text = " ".join(t for t in templates if isinstance(t, str))
            music = web or self.drawer_open or (
                "{music}" in text and not cfg.get("manualMusic", "").strip()
            )
            return music, web or "{focus}" in text

    def _loop(self) -> None:
        next_music = next_focus = 0.0
        while not self._stop_event.is_set():
            try:
                stamp = time.monotonic()
                music_needed, focus_needed = self._sensor_demand(stamp)
                if not music_needed:
                    next_music = 0.0
                elif stamp >= next_music:
                    music = detect_playing_music()
                    with self._lock:
                        self.detected_music = music
                    next_music = stamp + 2
                if not focus_needed:
                    next_focus = 0.0
                elif stamp >= next_focus:
                    focus = detect_safe_foreground_status()
                    with self._lock:
                        self.detected_focus = focus
                    next_focus = stamp + 2
                self.tick_once()
            except Exception:
                pass
            self._stop_event.wait(0.5)

    def get_state(self) -> Dict[str, Any]:
        with self._lock:
            now = time.time()
            cooldown_rem = max(0.0, MIN_OSC_INTERVAL_SEC - (now - self.last_osc_send_ts))
            hold_rem = max(0.0, self.chat_hold_until_ts - now) if self.active_chat_message else 0.0
            return {
                "version": VERSION,
                "config": self.config,
                "runtime": {
                    "currentBubble": self.current_bubble_text,
                    "isTyping": self.is_typing,
                    "detectedMusic": self.detected_music,
                    "detectedFocus": self.detected_focus,
                    "cooldownRemaining": round(cooldown_rem, 2),
                    "chatHoldRemaining": round(hold_rem, 1),
                    "afkDuration": self._format_afk_duration(now) if self.afk_started_ts else None,
                },
                "history": self.history[:15],
                "oscLogs": self.osc_logs[:20],
            }
