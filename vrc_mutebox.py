#!/usr/bin/env python3
"""
VRC-MuteBox v2.2.1 CLI & Standalone Executable Entrypoint
Compatible with both Python source execution and PyInstaller `--onefile --windowed` `.exe` builds.
"""
from __future__ import annotations

import argparse
import os
import sys
import webbrowser

# Guard against None stdout/stderr in PyInstaller `--windowed` builds
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from vrc_mutebox.engine import VERSION, MuteBoxEngine
from vrc_mutebox.osc import decode_osc_message, encode_osc_message
from vrc_mutebox.paths import get_resource_dir, get_user_data_dir


def run_self_test() -> int:
    """Smoke-test executed in CI on compiled `VRC-MuteBox.exe --self-test`."""
    pkt = encode_osc_message("/chatbox/input", ["CI SelfTest (≧▽≦)/", True, False])
    addr, args = decode_osc_message(pkt)
    assert addr == "/chatbox/input" and args == ["CI SelfTest (≧▽≦)/", True, False]

    res_dir = get_resource_dir()
    assert os.path.isfile(os.path.join(res_dir, "icons", "mutebox.ico")), "Missing bundled mutebox.ico"
    assert os.path.isfile(os.path.join(res_dir, "web", "index.html")), "Missing bundled web/index.html"

    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    root.update_idletasks()
    root.destroy()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="VRC-MuteBox — VRChat PC 桌面置顶悬浮窗 & OSC 无麦气泡状态盒"
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="切换为浏览器/手机局域网 Web 控制台模式（默认启动 PC 原生桌面悬浮窗）",
    )
    parser.add_argument("--port", type=int, default=7860, help="--web 模式下的 HTTP 端口 (默认: 7860)")
    parser.add_argument("--lan", action="store_true", help="--web 模式下允许局域网手机访问")
    parser.add_argument("--osc-host", default="127.0.0.1", help="VRChat OSC 目标 IP (默认: 127.0.0.1)")
    parser.add_argument("--osc-port", type=int, default=9000, help="VRChat OSC 端口 (默认: 9000)")
    parser.add_argument("--no-browser", action="store_true", help="--web 模式下不自动打开浏览器")
    parser.add_argument("--self-test", action="store_true", help="运行打包自检并立即退出 (CI 专用)")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    user_dir = get_user_data_dir()
    config_path = os.path.join(user_dir, "mutebox_config.json")

    engine = MuteBoxEngine(config_path=config_path, auto_start_thread=bool(args.web))
    if args.osc_host != "127.0.0.1" or args.osc_port != 9000:
        engine.update_config({"oscHost": args.osc_host, "oscPort": args.osc_port})

    if not args.web:
        from vrc_mutebox.overlay import run_overlay

        return run_overlay(engine)

    from vrc_mutebox.server import create_http_server, get_lan_ip

    bind_host = "0.0.0.0" if args.lan else "127.0.0.1"
    httpd = create_http_server(engine, bind_host=bind_host, port=args.port)
    local_url = f"http://127.0.0.1:{args.port}"
    print(f"VRC-MuteBox v{VERSION} [Web 模式] -> {local_url}")
    if args.lan:
        print(f"局域网地址 -> http://{get_lan_ip()}:{args.port}")
    if not args.no_browser:
        try:
            webbrowser.open(local_url)
        except Exception:
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        engine.stop()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        import traceback

        err_msg = traceback.format_exc()
        try:
            err_log = os.path.join(get_user_data_dir(), "startup_error.log")
            with open(err_log, "w", encoding="utf-8") as f:
                f.write(err_msg)
            if sys.platform == "win32":
                import ctypes

                ctypes.windll.user32.MessageBoxW(0, err_msg, "VRC-MuteBox Startup Error", 0x10)
        except Exception:
            pass
        sys.exit(1)
