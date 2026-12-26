<div align="center">
  <img src="icons/logo.svg" width="84" height="84" alt="VRC-MuteBox Logo" />
  <h1>VRC-MuteBox <code>v2.2.1</code></h1>
  <p><strong>Zero-Install Always-on-Top PC Floating Overlay &amp; OSC Chatbox Status Box for VRChat Mute Players</strong></p>
  <p>
    <a href="README.md">简体中文</a> · <strong>English</strong>
  </p>
  <p>
    Standalone single-file <code>VRC-MuteBox.exe</code> (No Python required) · <code>Alt+Q</code> instant typing with automatic focus return to VRChat · Live overhead bubble status pill
  </p>
  <p>
    <a href="https://github.com/monodykiu-ops/vrc-mutebox/actions/workflows/ci.yml"><img src="https://github.com/monodykiu-ops/vrc-mutebox/actions/workflows/ci.yml/badge.svg" alt="Build Windows EXE" /></a>
    <img src="https://img.shields.io/badge/Version-v2.2.1-06b6d4?style=flat-square" alt="v2.2.1" />
    <img src="https://img.shields.io/badge/Windows-Standalone%20.EXE-2563eb?style=flat-square" alt="Standalone EXE" />
    <img src="https://img.shields.io/badge/VRChat-Official%20OSC%20%26%20EAC%20Safe-8b5cf6?style=flat-square" alt="EAC Safe" />
    <img src="https://img.shields.io/badge/License-MIT-blue?style=flat-square" alt="MIT License" />
  </p>
</div>

---

## Why VRC-MuteBox?

When playing **VRChat on PC Desktop (Keyboard & Mouse)** as a Mute player, `Alt+Tab`ing out to a browser or external app every time you want to type a chatbox message, show your currently playing song, or toggle AFK completely breaks immersion.

**VRC-MuteBox** is built with **100% Python Standard Library (`Tkinter` + `Win32 API`, zero third-party dependencies)** as a lightweight native floating overlay with **1-click English / Chinese (`🌐 EN` / `🌐 中文`) UI switching**:

1. **Always-on-Top Mini Status Pill**: A compact translucent dark capsule in the corner of your screen showing your live VRChat overhead chatbox text in real time (no mirror needed to check what's above your head!). Draggable across multi-monitor setups and saves position automatically.
2. **`Alt + Q` Spotlight Quick Chat Bar → Auto Focus Return**: Press **`Alt + Q`** anytime in VRChat → a sleek bottom-center input bar pops up with focus → live `• • •` typing indicator syncs to VRChat → **press `Enter` to send and automatically return keyboard & mouse focus straight back to `VRChat.exe`** so your `WASD` movement never skips a beat!
3. **No-Browser Floating Control Drawer**: Click **`⚙ Panel`** on the pill to open the always-on-top drawer — click/add/edit/delete quick phrases, toggle music ticker & AFK timer, customize templates & opacity, or switch UI language (`🌐 EN` / `🌐 中文`) in one click.

---

## Global In-Game Hotkeys (100% EAC-Safe)

All hotkeys use official Windows `RegisterHotKey` API (no low-level keyboard hooks — **100% Easy Anti-Cheat safe**):

| Global Hotkey | Action |
| :--- | :--- |
| **`Alt + Q`** *(customizable)* | **Toggle bottom Quick Chat Bar** (`Enter` sends & returns focus to VRChat, `Esc` cancels & returns) |
| **`Alt + 1` ~ `Alt + 8`** | **Blind-send Quick Phrases 1–8** without opening any window or interrupting gameplay |
| **`Alt + M`** | Toggle automatic Status & Music Ticker ON/OFF |
| **`Alt + K`** | Toggle AFK Mode & live duration timer ON/OFF |

---

## Key Features

- **Zero Dependencies & Portable Single `.exe`**: Pure stdlib OSC 1.0 binary encoder/decoder (enforces VRChat's 144-char / 9-line limit & 1.65s rate-limit buffer so rapid messages never get dropped).
- **Chat Priority Hold + Hybrid 2-Line Overlay**: Chat messages stay pinned on line 1 (default 12s) while line 2 silently refreshes your current music/status (`notify=False` so background ticks never spam sound effects).
- **Automatic Music Detection (Windows SMTC + Win32 Fallback) & Privacy-Safe Foreground Status**:
  - Uses **Windows 10/11 SMTC** to detect playing tracks even when players are **minimized to the system tray or playing in a browser** (YouTube Music, Bilibili, Spotify, Apple Music, NetEase, QQ Music, etc.), automatically ignoring paused sessions, with instant Win32 fallback for legacy players (`{music}`).
  - Foreground app status (`{focus}`) uses a strict privacy whitelist (only displays safe labels like `VRChat`, `Unity`, `Blender`, `Photoshop`, `VS Code`, `OBS` — never leaks private chat or browser titles).
- **Trilingual UI (`简体中文` / `English` / `日本語`)**: Switch language instantly in both the desktop overlay drawer and the optional Web console (`--web --lan`).

![VRC-MuteBox Web Simulator Preview](docs/demo-preview.png)

---

## 30-Second Quick Start (Windows PC)

1. **Enable OSC in VRChat**:
   Press `R` (Action Menu) → **Options** → **OSC** → turn **Enabled** ON.
   *(Tip: Keep VRChat in its default Borderless Windowed mode so the always-on-top overlay renders above the game.)*
2. **Download & Run**:
   - **Option 1: Standalone `.exe` (Recommended — No Python needed)**
     Go to the [Latest Release](https://github.com/monodykiu-ops/vrc-mutebox/releases/latest) and download **`VRC-MuteBox.exe`** (or `VRC-MuteBox-Windows-x64.zip`). Double-click `VRC-MuteBox.exe` → click **`⚙ 面板` → `🌐 EN`** to switch to English. All settings are saved portably to `mutebox_config.json` right next to the `.exe`.
     > **Windows SmartScreen Notice**: Because the standalone `.exe` is an unsigned open-source build compiled directly by [GitHub Actions](https://github.com/monodykiu-ops/vrc-mutebox/actions/workflows/ci.yml), Windows may show *"Windows protected your PC"*. Click **More info → Run anyway**, or run directly from Python source below.
   - **Option 2: Run from Python Source (Python 3.8+)**
     Clone this repo and double-click `start_windows.bat` (or run `python vrc_mutebox.py`).
3. Press **`Alt + Q`** in VRChat and start chatting!

---

## Optional Web / Mobile LAN Mode

Prefer controlling your chatbox from a smartphone, tablet, or OVR Toolkit / XSOverlay?
```bash
python vrc_mutebox.py --web --lan
```
You can also try the interactive static demo online at: https://monodykiu-ops.github.io/vrc-mutebox/web/

---

## Development & Tests

```bash
# Run all 24 unit & integration tests (zero external dependencies)
python -m unittest discover -s tests -v

# Package portable source archive into dist/
python scripts/package_release.py
```

See [CHANGELOG.md](CHANGELOG.md) for full release history. Licensed under the [MIT License](LICENSE).
