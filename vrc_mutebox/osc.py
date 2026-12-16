"""
VRC-MuteBox — Zero-Dependency Open Sound Control (OSC 1.0) Encoder, Decoder & UDP Client
Complies with OSC 1.0 specification and official VRChat Chatbox / Avatar Parameter endpoints.
"""
from __future__ import annotations

import socket
import struct
from typing import Any, List, Sequence, Tuple, Union

OSCArg = Union[str, bool, int, float, None]

VRC_MAX_CHARS = 144
VRC_MAX_LINES = 9


def _pad4(raw: bytes) -> bytes:
    """Appends at least one null byte and pads to a 4-byte boundary per OSC 1.0 spec."""
    terminated = raw + b"\x00"
    rem = len(terminated) % 4
    if rem != 0:
        terminated += b"\x00" * (4 - rem)
    return terminated


def _read_osc_string(buf: bytes, offset: int) -> Tuple[str, int]:
    end = buf.find(b"\x00", offset)
    if end == -1:
        raise ValueError("Malformed OSC string: missing null terminator")
    text = buf[offset:end].decode("utf-8", errors="replace")
    next_offset = end + 1
    rem = next_offset % 4
    if rem != 0:
        next_offset += 4 - rem
    return text, next_offset


def sanitize_vrc_chatbox_text(text: str) -> str:
    """
    Normalizes and safely truncates text to VRChat's official Chatbox limits
    (max 9 lines and max 144 Unicode characters).
    """
    if not text:
        return ""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if len(lines) > VRC_MAX_LINES:
        lines = lines[:VRC_MAX_LINES]
    joined = "\n".join(lines)
    if len(joined) > VRC_MAX_CHARS:
        joined = joined[: VRC_MAX_CHARS - 1] + "…"
    return joined


def encode_osc_message(address: str, args: Sequence[OSCArg] = ()) -> bytes:
    """Encodes an OSC 1.0 message into a 4-byte aligned binary datagram."""
    if not address or not address.startswith("/"):
        raise ValueError(f"OSC address must start with '/': {address!r}")

    addr_bytes = _pad4(address.encode("utf-8"))
    type_tags: List[str] = [","]
    payload_parts: List[bytes] = []

    for arg in args:
        # Note: bool is a subclass of int in Python, so check isinstance(arg, bool) FIRST!
        if isinstance(arg, bool):
            type_tags.append("T" if arg else "F")
        elif arg is None:
            type_tags.append("N")
        elif isinstance(arg, int):
            type_tags.append("i")
            payload_parts.append(struct.pack(">i", arg))
        elif isinstance(arg, float):
            type_tags.append("f")
            payload_parts.append(struct.pack(">f", arg))
        elif isinstance(arg, str):
            type_tags.append("s")
            payload_parts.append(_pad4(arg.encode("utf-8")))
        else:
            raise TypeError(f"Unsupported OSC argument type: {type(arg).__name__}")

    tag_bytes = _pad4("".join(type_tags).encode("ascii"))
    return addr_bytes + tag_bytes + b"".join(payload_parts)


def decode_osc_message(packet: bytes) -> Tuple[str, List[OSCArg]]:
    """Decodes an OSC 1.0 binary datagram back into (address, [args...])."""
    address, offset = _read_osc_string(packet, 0)
    if offset >= len(packet):
        return address, []

    type_tag_str, offset = _read_osc_string(packet, offset)
    if not type_tag_str.startswith(","):
        raise ValueError(f"Invalid OSC type tag string: {type_tag_str!r}")

    args: List[OSCArg] = []
    for tag in type_tag_str[1:]:
        if tag == "T":
            args.append(True)
        elif tag == "F":
            args.append(False)
        elif tag == "N":
            args.append(None)
        elif tag == "i":
            (val,) = struct.unpack(">i", packet[offset : offset + 4])
            args.append(val)
            offset += 4
        elif tag == "f":
            (val,) = struct.unpack(">f", packet[offset : offset + 4])
            args.append(val)
            offset += 4
        elif tag == "s":
            s_val, offset = _read_osc_string(packet, offset)
            args.append(s_val)
        else:
            raise ValueError(f"Unsupported OSC type tag: {tag!r}")

    return address, args


class VRCOSCClient:
    """Thread-safe UDP OSC sender for VRChat (default 127.0.0.1:9000)."""

    def __init__(self, host: str = "127.0.0.1", port: int = 9000) -> None:
        self.host = host
        self.port = int(port)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def update_target(self, host: str, port: int) -> None:
        self.host = host.strip() or "127.0.0.1"
        self.port = int(port)

    def send_raw(self, address: str, args: Sequence[OSCArg] = ()) -> bytes:
        packet = encode_osc_message(address, args)
        self._sock.sendto(packet, (self.host, self.port))
        return packet

    def send_chatbox(self, text: str, immediate: bool = True, notify: bool = False) -> Tuple[str, bytes]:
        clean = sanitize_vrc_chatbox_text(text)
        pkt = self.send_raw("/chatbox/input", [clean, bool(immediate), bool(notify)])
        return clean, pkt

    def clear_chatbox(self) -> bytes:
        return self.send_raw("/chatbox/input", ["", True, False])

    def send_typing(self, is_typing: bool) -> bytes:
        return self.send_raw("/chatbox/typing", [bool(is_typing)])

    def send_avatar_parameter(self, param_name: str, value: Union[bool, int, float]) -> bytes:
        clean_name = param_name.strip().lstrip("/")
        if clean_name.startswith("avatar/parameters/"):
            address = "/" + clean_name
        else:
            address = f"/avatar/parameters/{clean_name}"
        return self.send_raw(address, [value])

    def close(self) -> None:
        try:
            self._sock.close()
        except OSError:
            pass
