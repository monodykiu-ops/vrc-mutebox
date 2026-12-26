"""
Automated Unit & Integration Tests for VRC-MuteBox
Run with: `python -m unittest discover -s tests -v` (zero external dependencies)
"""
from __future__ import annotations

import json
import os
import socket
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import Mock, patch

from vrc_mutebox.engine import MuteBoxEngine
from vrc_mutebox.osc import (
    VRCOSCClient,
    decode_osc_message,
    encode_osc_message,
    sanitize_vrc_chatbox_text,
)
from vrc_mutebox.overlay import (
    GlobalHotkeyManager,
    HOTKEY_ID_CHAT,
    MOD_ALT,
    MOD_CONTROL,
    MOD_SHIFT,
    MuteBoxOverlayApp,
    parse_hotkey_spec,
    run_overlay,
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

    def test_atomic_config_save_preserves_existing_file_on_failure(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            cfg_path = os.path.join(folder, "mutebox_config.json")
            engine = MuteBoxEngine(config_path=cfg_path, auto_start_thread=False)
            self.addCleanup(engine.stop)
            engine.update_config({"customStatus": "稳定版本内容"})
            with open(cfg_path, "r", encoding="utf-8") as f:
                original_raw = f.read()

            with patch("vrc_mutebox.engine.json.dump", side_effect=OSError("disk full")):
                engine.config["customStatus"] = "坏掉的内容"
                engine.save_config()

            with open(cfg_path, "r", encoding="utf-8") as f:
                self.assertEqual(f.read(), original_raw)
            leftovers = [n for n in os.listdir(folder) if n.endswith(".tmp")]
            self.assertEqual(leftovers, [])

    def test_static_prefix_traversal_and_config_validation(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            web_dir = os.path.join(folder, "web")
            sibling_dir = os.path.join(folder, "web_secret")
            os.makedirs(web_dir)
            os.makedirs(sibling_dir)
            with open(os.path.join(web_dir, "index.html"), "w", encoding="utf-8") as f:
                f.write("ok")
            with open(os.path.join(sibling_dir, "secret.txt"), "w", encoding="utf-8") as f:
                f.write("TOP_SECRET")

            engine = MuteBoxEngine(config_path=None, auto_start_thread=False)
            httpd = create_http_server(engine, bind_host="127.0.0.1", port=0, web_dir=web_dir)
            http_port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{http_port}"
            try:
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(base + "/../web_secret/secret.txt", timeout=3)
                self.assertEqual(ctx.exception.code, 404)

                for bad_payload in (
                    {"oscPort": "not-a-number"},
                    {"oscPort": 70000},
                    {"quickPhrases": "bad"},
                    {"language": "fr"},
                    ["not-an-object"],
                ):
                    req = urllib.request.Request(
                        base + "/api/config",
                        data=json.dumps(bad_payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                        urllib.request.urlopen(req, timeout=3)
                    self.assertEqual(err_ctx.exception.code, 400)
                    body = json.loads(err_ctx.exception.read().decode("utf-8"))
                    self.assertFalse(body["ok"])

                # CORS whitelist check
                for trusted in ("http://127.0.0.1:7860", "https://monodykiu-ops.github.io"):
                    req_ok = urllib.request.Request(base + "/api/state", headers={"Origin": trusted})
                    with urllib.request.urlopen(req_ok, timeout=3) as resp_ok:
                        self.assertEqual(resp_ok.headers.get("Access-Control-Allow-Origin"), trusted)

                req_bad = urllib.request.Request(
                    base + "/api/state", headers={"Origin": "https://evil.example"}
                )
                with urllib.request.urlopen(req_bad, timeout=3) as resp_bad:
                    self.assertIsNone(resp_bad.headers.get("Access-Control-Allow-Origin"))
            finally:
                httpd.shutdown()
                httpd.server_close()
                engine.stop()

    def test_rapid_manual_chat_is_rate_limited_and_flushed_on_tick(self) -> None:
        engine = MuteBoxEngine(config_path=None, auto_start_thread=False)
        self.addCleanup(engine.stop)
        engine.update_config({"tickerEnabled": False})
        with patch.object(engine.osc, "send_chatbox", side_effect=lambda t, **kw: (t, b"pkt")) as send_mock:
            r1 = engine.send_chat_message("第一条")
            self.assertFalse(r1["queued"])
            r2 = engine.send_chat_message("第二条")
            self.assertTrue(r2["queued"])
            self.assertEqual(send_mock.call_count, 1)

            # Still in cooldown -> should not flush yet
            self.assertIsNone(engine.tick_once(now_ts=engine.last_osc_send_ts + 0.5))
            self.assertEqual(send_mock.call_count, 1)

            # After cooldown -> flushes queued manual message immediately
            flushed = engine.tick_once(now_ts=engine.last_osc_send_ts + 2.0)
            self.assertEqual(flushed, "第二条")
            self.assertEqual(send_mock.call_count, 2)

    def test_afk_toggle_triggers_immediate_ticker_refresh(self) -> None:
        engine = MuteBoxEngine(config_path=None, auto_start_thread=False)
        self.addCleanup(engine.stop)
        engine.update_config({"tickerEnabled": True, "tickerIntervalSeconds": 30})
        engine.last_ticker_ts = 1000.0
        engine.last_osc_send_ts = 1000.0

        engine.update_config({"afkEnabled": True, "afkMessage": "💤 AFK 测试"})
        self.assertEqual(engine.last_ticker_ts, 0.0)
        with patch.object(engine.osc, "send_chatbox", side_effect=lambda t, **kw: (t, b"pkt")):
            out = engine.tick_once(now_ts=1002.0)
            self.assertEqual(out, "💤 AFK 测试")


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
                    text_field = next(w for w in dialog.winfo_children() if isinstance(w, tk.Text))
                    self.assertEqual(text_field.get("1.0", "end-1c"), original["text"])
                    text_field.delete("1.0", tk.END)
                    text_field.insert("1.0", "修改后的短语\n第二行")
                    next(w for w in dialog.winfo_children()
                         if isinstance(w, tk.Button) and w.cget("text") == action).invoke()
                engine.send_chat_message.assert_not_called()
                app._handle_hotkey(HOTKEY_ID_PHRASE_BASE + 3)
                engine.send_chat_message.assert_called_once_with("修改后的短语\n第二行", immediate=True)
                loaded = MuteBoxEngine(path, auto_start_thread=False)
                self.addCleanup(loaded.stop)
                self.assertEqual(loaded.config["quickPhrases"][2], dict(original, text="修改后的短语\n第二行"))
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

    def test_overlay_renders_more_than_ten_phrases(self) -> None:
        if sys.platform != "win32" and not os.environ.get("DISPLAY"):
            self.skipTest("No GUI display available in headless CI")

        engine = MuteBoxEngine(config_path=None, auto_start_thread=False)
        twelve = [
            {"id": f"p{i}", "category": "互动", "label": f"短语{i}", "text": f"内容{i}"}
            for i in range(1, 13)
        ]
        engine.update_config({"quickPhrases": twelve, "tickerEnabled": False})
        app = MuteBoxOverlayApp(engine)
        try:
            app.toggle_drawer()
            app.root.update()
            self.assertEqual(len(app.phrases_container.winfo_children()), 12)
        finally:
            app.quit()

    @unittest.skipUnless(sys.platform == "win32", "Win32 hotkey API")
    def test_hotkey_conflict_reported_and_getmessage_error_exits(self) -> None:
        fake_user32 = Mock()
        fake_user32.RegisterHotKey.side_effect = lambda _hwnd, hid, _mods, _vk: 0 if hid == HOTKEY_ID_CHAT else 1
        fake_user32.GetMessageW.return_value = -1
        fake_kernel32 = Mock()
        fake_kernel32.GetCurrentThreadId.return_value = 12345

        mgr = GlobalHotkeyManager(lambda _hid: None)
        with patch("vrc_mutebox.overlay.ctypes.windll.user32", fake_user32), \
             patch("vrc_mutebox.overlay.ctypes.windll.kernel32", fake_kernel32):
            failed = mgr.start("Alt+Q", phrase_hotkeys=False)
            self.assertEqual(failed, ["Alt+Q"])
            mgr._thread.join(timeout=1.0)
            self.assertFalse(mgr._thread.is_alive())

    def test_run_overlay_already_running_stops_engine_and_uses_custom_hotkey(self) -> None:
        if sys.platform != "win32" and not os.environ.get("DISPLAY"):
            self.skipTest("No GUI display available in headless CI")

        engine = MuteBoxEngine(config_path=None, auto_start_thread=False)
        engine.update_config({"chatHotkey": "F8"})
        with patch("vrc_mutebox.overlay.acquire_single_instance_mutex", return_value=None), \
             patch("vrc_mutebox.overlay.messagebox.showinfo") as mock_info, \
             patch.object(engine, "stop", wraps=engine.stop) as mock_stop:
            rc = run_overlay(engine)
            self.assertEqual(rc, 0)
            mock_stop.assert_called_once()
            self.assertIsNone(engine._worker)
            self.assertIn("F8", mock_info.call_args[0][1])

    def test_overlay_clearing_chat_input_stops_typing_and_clamps_offscreen_pill(self) -> None:
        if sys.platform != "win32" and not os.environ.get("DISPLAY"):
            self.skipTest("No GUI display available in headless CI")

        engine = MuteBoxEngine(config_path=None, auto_start_thread=False)
        engine.update_config({"tickerEnabled": False, "pillX": 99999, "pillY": 99999})
        app = MuteBoxOverlayApp(engine)
        try:
            app.root.update_idletasks()
            vx, vy, vw, vh = app._get_virtual_screen_bounds()
            self.assertLessEqual(app.pill_win.winfo_x(), vx + vw - 120)
            self.assertLessEqual(app.pill_win.winfo_y(), vy + vh - 38)

            app.show_chat_bar()
            app.chat_var.set("你好")
            self.assertTrue(engine.is_typing)
            app.chat_var.set("")
            self.assertFalse(engine.is_typing)
        finally:
            app.quit()

    def test_settings_save_button_visible_and_persists_afk_message(self) -> None:
        if sys.platform != "win32" and not os.environ.get("DISPLAY"):
            self.skipTest("No GUI display available in headless CI")

        with tempfile.TemporaryDirectory() as folder:
            cfg_path = os.path.join(folder, "mutebox_config.json")
            engine = MuteBoxEngine(config_path=cfg_path, auto_start_thread=False)
            engine.update_config({"tickerEnabled": False})
            app = MuteBoxOverlayApp(engine)
            try:
                app.toggle_drawer()
                app._switch_tab("settings")
                app.root.update()

                self.assertTrue(app.btn_save_cfg.winfo_ismapped())
                btn_bottom = (
                    app.btn_save_cfg.winfo_rooty()
                    + app.btn_save_cfg.winfo_height()
                    - app.drawer_win.winfo_rooty()
                )
                self.assertLessEqual(btn_bottom, app.drawer_win.winfo_height())

                app.ent_afk_msg.delete(0, "end")
                app.ent_afk_msg.insert(0, "🍵 出去买杯奶茶 ({afk_duration})")
                app.btn_save_cfg.event_generate("<Button-1>")
                app.root.update()

                self.assertEqual(engine.config["afkMessage"], "🍵 出去买杯奶茶 ({afk_duration})")
                reloaded = MuteBoxEngine(config_path=cfg_path, auto_start_thread=False)
                self.addCleanup(reloaded.stop)
                self.assertEqual(reloaded.config["afkMessage"], "🍵 出去买杯奶茶 ({afk_duration})")
            finally:
                app.quit()

    def test_overlay_language_switch_zh_en_and_persists(self) -> None:
        if sys.platform != "win32" and not os.environ.get("DISPLAY"):
            self.skipTest("No GUI display available in headless CI")

        with tempfile.TemporaryDirectory() as folder:
            cfg_path = os.path.join(folder, "mutebox_config.json")
            engine = MuteBoxEngine(config_path=cfg_path, auto_start_thread=False)
            engine.update_config({"tickerEnabled": False})
            app = MuteBoxOverlayApp(engine)
            try:
                app.toggle_drawer()
                app.root.update()
                self.assertEqual(app.btn_drawer_toggle.cget("text"), "⚙ 面板")
                self.assertEqual(app.btn_save_cfg.cget("text"), "💾 保存设置并立即生效")

                app._toggle_language()
                app.root.update()
                self.assertEqual(engine.config["language"], "en")
                self.assertEqual(app.btn_drawer_toggle.cget("text"), "⚙ Panel")
                self.assertEqual(app.btn_save_cfg.cget("text"), "💾 Save & Apply")
                self.assertEqual(app.btn_t_lang.cget("text"), "🌐 日本語")

                app._toggle_language()
                app.root.update()
                self.assertEqual(engine.config["language"], "ja")
                self.assertEqual(app.btn_drawer_toggle.cget("text"), "⚙ パネル")
                self.assertEqual(app.btn_save_cfg.cget("text"), "💾 保存して適用")
                self.assertEqual(app.btn_t_lang.cget("text"), "🌐 中文")

                reloaded = MuteBoxEngine(config_path=cfg_path, auto_start_thread=False)
                self.addCleanup(reloaded.stop)
                self.assertEqual(reloaded.config["language"], "ja")
            finally:
                app.quit()


if __name__ == "__main__":
    unittest.main()
