"""
VRC-MuteBox — Lightweight Zero-Dependency VRChat OSC Chatbox & Status Companion
"""
from .engine import VERSION, MuteBoxEngine
from .osc import VRCOSCClient, decode_osc_message, encode_osc_message, sanitize_vrc_chatbox_text

__all__ = [
    "VERSION",
    "MuteBoxEngine",
    "VRCOSCClient",
    "encode_osc_message",
    "decode_osc_message",
    "sanitize_vrc_chatbox_text",
]
