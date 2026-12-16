#!/usr/bin/env python3
"""
VRC-MuteBox CLI Entrypoint
Zero external dependencies! Run `python vrc_mutebox.py` (or double-click `start_windows.bat`).
"""
from __future__ import annotations

import argparse
import os
import sys
import webbrowser

from vrc_mutebox.engine import VERSION, MuteBoxEngine
from vrc_mutebox.server import create_http_server, get_lan_ip


def main() -> int:
    parser = argparse.ArgumentParser(
        description="VRC-MuteBox — VRChat 无麦党 (Mute) & 听歌挂机党轻量 OSC 气泡状态盒"
    )
    parser.add_argument("--port", type=int, default=7860, help="本地 Web 控制台端口 (默认: 7860)")
    parser.add_argument(
        "--lan",
        action="store_true",
        help="允许局域网访问（开启后可用手机/平板在头显内无线打字发气泡！）",
    )
    parser.add_argument("--osc-host", default="127.0.0.1", help="VRChat OSC 目标 IP (默认: 127.0.0.1)")
    parser.add_argument("--osc-port", type=int, default=9000, help="VRChat OSC 端口 (默认: 9000)")
    parser.add_argument("--no-browser", action="store_true", help="启动时不自动打开浏览器")
    args = parser.parse_args()

    root_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(root_dir, "mutebox_config.json")

    engine = MuteBoxEngine(config_path=config_path, auto_start_thread=True)
    if args.osc_host != "127.0.0.1" or args.osc_port != 9000:
        engine.update_config({"oscHost": args.osc_host, "oscPort": args.osc_port})

    bind_host = "0.0.0.0" if args.lan else "127.0.0.1"
    httpd = create_http_server(engine, bind_host=bind_host, port=args.port)

    local_url = f"http://127.0.0.1:{args.port}"
    print("=" * 62)
    print(f"  VRC-MuteBox v{VERSION} — VRChat OSC 无麦气泡与音乐状态盒")
    print("=" * 62)
    print(f"  [OSC 目标]    udp://{engine.config['oscHost']}:{engine.config['oscPort']}")
    print(f"  [电脑控制台]  {local_url}")
    if args.lan:
        lan_ip = get_lan_ip()
        print(f"  [手机无线端]  http://{lan_ip}:{args.port}  (同一 Wi-Fi 下手机打开即可打字)")
    else:
        print("  [提示]        添加 --lan 参数可开启手机/平板局域网无线打字面板")
    print("  [游戏内设置]  请确保 VRChat 圆盘菜单 -> Options -> OSC -> Enabled 已开启")
    print("=" * 62)
    print("  按 Ctrl+C 停止退出...")

    if not args.no_browser:
        try:
            webbrowser.open(local_url)
        except Exception:
            pass

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n正在关闭 VRC-MuteBox...")
    finally:
        httpd.server_close()
        engine.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
