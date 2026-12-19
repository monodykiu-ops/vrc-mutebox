"""
VRC-MuteBox Local HTTP & REST API Server (100% Python Standard Library)
Serves the glassmorphic MuteBox Web UI for desktop browser, OVR Toolkit / XSOverlay,
or smartphone remote control over LAN (--lan).
"""
from __future__ import annotations

import json
import mimetypes
import os
import socket
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from .engine import MuteBoxEngine
from .paths import get_resource_dir


def get_lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def create_http_server(
    engine: MuteBoxEngine,
    bind_host: str = "127.0.0.1",
    port: int = 7860,
    web_dir: Optional[str] = None,
) -> ThreadingHTTPServer:
    root_dir = get_resource_dir()
    static_dir = os.path.abspath(web_dir or os.path.join(root_dir, "web"))

    class MuteBoxHandler(BaseHTTPRequestHandler):
        def log_message(self, _format: str, *_args: Any) -> None:
            # Keep console clean from 1Hz polling noise
            pass

        def _send_json(self, payload: Dict[str, Any], status: int = 200) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(raw)

        def do_OPTIONS(self) -> None:
            self.send_response(HTTPStatus.NO_CONTENT)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()

        def _read_json_body(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            body = self.rfile.read(min(length, 262144))
            return json.loads(body.decode("utf-8"))

        def _serve_static(self, rel_path: str) -> None:
            if rel_path in ("", "/"):
                rel_path = "index.html"
            clean_rel = os.path.normpath(rel_path.lstrip("/"))
            full_path = os.path.abspath(os.path.join(static_dir, clean_rel))
            if not full_path.startswith(static_dir) or not os.path.isfile(full_path):
                self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                return

            ctype, _ = mimetypes.guess_type(full_path)
            if not ctype:
                ctype = "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
                ctype += "; charset=utf-8"

            with open(full_path, "rb") as f:
                data = f.read()

            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/api/state":
                engine.watch_web_sensors()
                self._send_json({"ok": True, **engine.get_state()})
                return
            self._serve_static(parsed.path)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            try:
                body = self._read_json_body()
            except Exception as err:
                self._send_json({"ok": False, "error": f"Invalid JSON: {err}"}, status=400)
                return

            if parsed.path == "/api/chat":
                text = str(body.get("text", ""))
                notify = body.get("notify")
                immediate = bool(body.get("immediate", True))
                res = engine.send_chat_message(text, notify=notify, immediate=immediate)
                self._send_json({**res, **engine.get_state()})
                return

            if parsed.path == "/api/typing":
                active = bool(body.get("active", False))
                res = engine.set_typing(active)
                self._send_json(res)
                return

            if parsed.path == "/api/clear":
                res = engine.clear_bubble()
                self._send_json({**res, **engine.get_state()})
                return

            if parsed.path == "/api/config":
                state = engine.update_config(body)
                self._send_json({"ok": True, **state})
                return

            if parsed.path == "/api/avatar-param":
                name = str(body.get("name", "")).strip()
                val = body.get("value", True)
                if not name:
                    self._send_json({"ok": False, "error": "Missing parameter name"}, status=400)
                    return
                res = engine.trigger_avatar_param(name, val)
                self._send_json({**res, **engine.get_state()})
                return

            self._send_json({"ok": False, "error": "Unknown API endpoint"}, status=404)

    return ThreadingHTTPServer((bind_host, int(port)), MuteBoxHandler)
