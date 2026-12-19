import sys
import unittest
from unittest.mock import Mock, call, patch

from vrc_mutebox.engine import MuteBoxEngine
from vrc_mutebox import sensors


class TestBackgroundWork(unittest.TestCase):
    def setUp(self):
        self.engine = MuteBoxEngine(auto_start_thread=False)
        self.addCleanup(self.engine.stop)

    def test_sensor_consumers(self):
        engine = self.engine
        engine.update_config({"tickerEnabled": False})
        self.assertEqual(engine._sensor_demand(10), (False, False))
        engine.drawer_open = True
        self.assertEqual(engine._sensor_demand(10), (True, False))
        engine.drawer_open = False
        with patch("time.monotonic", return_value=10):
            engine.watch_web_sensors()
        self.assertEqual(engine._sensor_demand(12), (True, True))
        self.assertEqual(engine._sensor_demand(16), (False, False))
        engine.update_config({"tickerEnabled": True, "manualMusic": "manual"})
        self.assertEqual(engine._sensor_demand(16), (False, True))
        engine.update_config({"afkEnabled": True, "afkMessage": "{time}"})
        self.assertEqual(engine._sensor_demand(16), (False, False))

    def test_typing_burst_and_idle(self):
        engine = self.engine
        engine.update_config({"tickerEnabled": False})
        with patch.object(engine.osc, "send_typing", return_value=b"") as send:
            for i in range(100):
                stamp = 100 + i / 10
                with patch("time.monotonic", return_value=stamp), patch("time.time", return_value=stamp):
                    engine.set_typing(True)
            engine.tick_once(114)
            self.assertTrue(engine.is_typing)
            engine.tick_once(115)
            self.assertEqual(send.call_args_list, [call(True)] * 5 + [call(False)])

    @unittest.skipUnless(sys.platform == "win32", "Win32 enumeration")
    def test_track_changes_and_window_replacement(self):
        api = Mock()
        api.EnumWindows.side_effect = lambda cb, _: cb(42, 0)
        tracks = [("first", 1), ("second", 1), None, ("replacement", 2)]
        with patch.object(sensors, "_player_cache", window=None), \
             patch.object(sensors.ctypes, "windll", user32=api), \
             patch.object(sensors, "_read_track", side_effect=tracks):
            self.assertEqual(sensors.detect_playing_music(), "first")
            self.assertEqual(sensors.detect_playing_music(), "second")
            self.assertEqual(api.EnumWindows.call_count, 1)
            self.assertEqual(sensors.detect_playing_music(), "replacement")
            self.assertEqual(api.EnumWindows.call_count, 2)
