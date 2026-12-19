"""
Automated Unit & Integration Tests for VRC-MuteBox
Run with: `python -m unittest discover -s tests -v` (zero external dependencies)
"""
from __future__ import annotations

import json
import socket
import threading
import unittest
import urllib.request

from vrc_mutebox.engine import MuteBoxEngine
from vrc_mutebox.osc import (
    VRCOSCClient,
    decode_osc_message,
    encode_osc_message,
    sanitize_vrc_chatbox_text,
)
from vrc_mutebox.overlay import (
    MOD_ALT,
    MOD_CONTROL,
    MOD_SHIFT,
    MuteBoxOverlayApp,
    parse_hotkey_spec,
)
from vrc_mutebox.server import create_http_server


class TestOSCProtocol(unittest.TestCase):
    def test_four_byte_alignment_and_utf8_roundtrip(self) -> None:
        samples = [
            "",
            "a",
            "ab",
            "abc",
            "abcd",
            "晚上好呀！(≧▽≦)/ ✨",
            "🎵 YOASOBI - 群青 | 🕒 21:30",
        ]
        for s in samples:
            pkt = encode_osc_message("/chatbox/input", [s, True, False])
            self.assertEqual(len(pkt) % 4, 0, f"Packet length not 4-byte aligned for {s!r}")
            addr, args = decode_osc_message(pkt)
            self.assertEqual(addr, "/chatbox/input")
            self.assertEqual(args, [s, True, False])

    def test_numeric_and_boolean_avatar_parameters(self) -> None:
        pkt_bool = encode_osc_message("/avatar/parameters/AFK", [True])
        self.assertEqual(decode_osc_message(pkt_bool), ("/avatar/parameters/AFK", [True]))

        pkt_int = encode_osc_message("/avatar/parameters/OutfitIndex", [3])
        self.assertEqual(decode_osc_message(pkt_int), ("/avatar/parameters/OutfitIndex", [3]))

        pkt_float = encode_osc_message("/avatar/parameters/HueShift", [0.75])
        addr, args = decode_osc_message(pkt_float)
        self.assertEqual(addr, "/avatar/parameters/HueShift")
        self.assertAlmostEqual(float(args[0]), 0.75, places=5)

    def test_vrchat_144_char_and_9_line_limits(self) -> None:
        ten_lines = "\n".join(f"Line {i}" for i in range(1, 12))
        clipped_lines = sanitize_vrc_chatbox_text(ten_lines)
        self.assertEqual(len(clipped_lines.split("\n")), 9)

        long_str = "喵" * 200
        clipped_chars = sanitize_vrc_chatbox_text(long_str)
        self.assertEqual(len(clipped_chars), 144)
        self.assertTrue(clipped_chars.endswith("…"))

    def test_real_udp_loopback_delivery(self) -> None:
        recv_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        recv_sock.bind(("127.0.0.1", 0))
        recv_sock.settimeout(2.0)
        port = recv_sock.getsockname()[1]

        client = VRCOSCClient("127.0.0.1", port)
        try:
            client.send_chatbox("你好 VRChat!", immediate=True, notify=True)
            data, _ = recv_sock.recvfrom(2048)
            self.assertEqual(
                decode_osc_message(data),
                ("/chatbox/input", ["你好 VRChat!", True, True]),
            )

            client.send_typing(True)
            data2, _ = recv_sock.recvfrom(2048)
            self.assertEqual(decode_osc_message(data2), ("/chatbox/typing", [True]))
        finally:
            client.close()
            recv_sock.close()


class TestEngineAndHTTPServer(unittest.TestCase):
    def test_chat_priority_hold_and_hybrid_overlay(self) -> None:
        recv_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        recv_sock.bind(("127.0.0.1", 0))
        recv_sock.settimeout(2.0)
        port = recv_sock.getsockname()[1]

        engine = MuteBoxEngine(config_path=None, auto_start_thread=False)
        engine.update_config(
            {
                "oscHost": "127.0.0.1",
                "oscPort": port,
                "tickerEnabled": True,
                "hybridOverlay": True,
                "manualMusic": "Aimer - 残響散歌",
                "templates": ["🎵 {music}"],
                "chatHoldSeconds": 10,
            }
        )
        try:
            res = engine.send_chat_message("可以拍张合照吗？📸", notify=True)
            self.assertIn("可以拍张合照吗？📸\n🎵 Aimer - 残響散歌", res["sentText"])

            raw_pkt, _ = recv_sock.recvfrom(2048)
            addr, args = decode_osc_message(raw_pkt)
            self.assertEqual(addr, "/chatbox/input")
            self.assertEqual(args[2], True)  # Manual chat notifies sound

            # Advance time by 7s -> ticker updates silently (notify=False) while keeping active chat on line 1!
            t_future = engine.last_osc_send_ts + 7.0
            ticked = engine.tick_once(now_ts=t_future)
            self.assertIsNotNone(ticked)
            raw_pkt2, _ = recv_sock.recvfrom(2048)
            _, args2 = decode_osc_message(raw_pkt2)
            self.assertEqual(args2[2], False)  # Background ticker MUST NOT spam sound!
        finally:
            engine.stop()
            recv_sock.close()

    def test_http_rest_api_endpoints(self) -> None:
        recv_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        recv_sock.bind(("127.0.0.1", 0))
        osc_port = recv_sock.getsockname()[1]

        engine = MuteBoxEngine(config_path=None, auto_start_thread=False)
        engine.update_config({"oscHost": "127.0.0.1", "oscPort": osc_port})
        httpd = create_http_server(engine, bind_host="127.0.0.1", port=0)
        http_port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()

        base = f"http://127.0.0.1:{http_port}"
        try:
            # GET /api/state
            with urllib.request.urlopen(base + "/api/state", timeout=3) as resp:
                state = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(state["ok"])

            # POST /api/chat
            req = urllib.request.Request(
                base + "/api/chat",
                data=json.dumps({"text": "测试 HTTP 发送"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3) as resp2:
                chat_res = json.loads(resp2.read().decode("utf-8"))
                self.assertIn("测试 HTTP 发送", chat_res["runtime"]["currentBubble"])
        finally:
            httpd.shutdown()
            httpd.server_close()
            engine.stop()
            recv_sock.close()


class TestDesktopOverlay(unittest.TestCase):
    def test_hotkey_spec_parser(self) -> None:
        mods, vk = parse_hotkey_spec("Alt+Z")
        self.assertEqual(mods, MOD_ALT)
        self.assertEqual(vk, ord("Z"))

        mods2, vk2 = parse_hotkey_spec("Ctrl+Shift+F8")
        self.assertEqual(mods2, MOD_CONTROL | MOD_SHIFT)
        self.assertEqual(vk2, 0x77)  # VK_F8

        with self.assertRaises(ValueError):
            parse_hotkey_spec("Alt+UnknownKey")

    def test_edit_phrase_keeps_hotkey_and_persists(self):
        import tempfile
        import tkinter as tk
        import sys
        from unittest.mock import Mock
        from vrc_mutebox.overlay import HOTKEY_ID_PHRASE_BASE

        if sys.platform != "win32":
            self.skipTest("Windows desktop")
        with tempfile.TemporaryDirectory() as folder:
            path = folder + "/config.json"
            engine = MuteBoxEngine(path, auto_start_thread=False)
            engine.send_chat_message = Mock()
            app = MuteBoxOverlayApp(engine)
            try:
                app.toggle_drawer()
                app.root.update()
                original = engine.config["quickPhrases"][2].copy()
                for action in ("取消", "保存"):
                    card = app.phrases_container.winfo_children()[2]
                    edit = next(w for w in card.winfo_children() if w.cget("text") == "编辑")
                    edit.event_generate("<Button-1>")
                    app.root.update()
                    dialog = app.root.grab_current()
                    fields = [w for w in dialog.winfo_children() if isinstance(w, tk.Entry)]
                    self.assertEqual(fields[1].get(), original["text"])
                    fields[1].delete(0, tk.END)
                    fields[1].insert(0, "修改后的短语")
                    next(w for w in dialog.winfo_children()
                         if isinstance(w, tk.Button) and w.cget("text") == action).invoke()
                engine.send_chat_message.assert_not_called()
                app._handle_hotkey(HOTKEY_ID_PHRASE_BASE + 3)
                engine.send_chat_message.assert_called_once_with("修改后的短语", immediate=True)
                loaded = MuteBoxEngine(path, auto_start_thread=False)
                self.addCleanup(loaded.stop)
                self.assertEqual(loaded.config["quickPhrases"][2], dict(original, text="修改后的短语"))
            finally:
                app.quit()

    def test_overlay_lifecycle_and_chat_bar_submit(self) -> None:
        import os
        import sys

        if sys.platform != "win32" and not os.environ.get("DISPLAY"):
            self.skipTest("No GUI display available in headless CI")

        recv_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        recv_sock.bind(("127.0.0.1", 0))
        recv_sock.settimeout(2.0)
        osc_port = recv_sock.getsockname()[1]

        engine = MuteBoxEngine(config_path=None, auto_start_thread=False)
        engine.update_config({"oscHost": "127.0.0.1", "oscPort": osc_port, "tickerEnabled": False})

        app = MuteBoxOverlayApp(engine)
        try:
            app.show_chat_bar()
            self.assertTrue(app._chat_open)
            app.chat_var.set("悬浮窗极速发送测试 (≧▽≦)/")
            app._on_chat_submit()
            self.assertFalse(app._chat_open)

            pkt, _ = recv_sock.recvfrom(2048)
            # First packet may be /chatbox/typing True from chat_var trace; drain until /chatbox/input
            addr, args = decode_osc_message(pkt)
            while addr != "/chatbox/input":
                pkt, _ = recv_sock.recvfrom(2048)
                addr, args = decode_osc_message(pkt)

            self.assertEqual(addr, "/chatbox/input")
            self.assertEqual(args[0], "悬浮窗极速发送测试 (≧▽≦)/")

            # Toggle drawer & switch settings tab
            app.toggle_drawer()
            self.assertTrue(app._drawer_open)
            app._switch_tab("settings")
            app._switch_tab("phrases")
            app.toggle_drawer()
            self.assertFalse(app._drawer_open)
        finally:
            app.quit()
            recv_sock.close()


if __name__ == "__main__":
    unittest.main()
