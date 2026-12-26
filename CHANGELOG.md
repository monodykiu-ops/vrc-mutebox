# Changelog

All notable changes to **VRC-MuteBox** are documented in this file.

## [2.2.1] - 2026-12-26

### Added
- **Japanese UI Support (`日本語`)**: Expanded `vrc_mutebox/i18n.py` and Web UI to support 1-click **Chinese / English / Japanese (`中文` → `English` → `日本語`)** live switching with full persistence across desktop overlay and Web console.

## [2.2.0] - 2026-12-26

### Added
- **Bilingual Chinese / English UI (`🌐 EN` / `🌐 中文`)**:
  - Added zero-dependency `vrc_mutebox/i18n.py` and `language` config option (`"zh"` / `"en"`), with 1-click live switching in both the desktop overlay drawer and Web console without restarting.
  - Added full English documentation (`README_EN.md`) with Windows SmartScreen guidance and bilingual README switcher.
- **Windows SMTC (System Media Transport Controls) Music Detection**:
  - Added a persistent hidden Windows 10/11 SMTC WinRT bridge in `vrc_mutebox/sensors.py` (zero pip dependencies) that detects currently playing tracks even when players are minimized to the system tray or playing in browsers (YouTube Music, Bilibili, Spotify, Apple Music, NetEase, QQ Music, etc.), automatically ignoring paused sessions and falling back seamlessly to Win32 window-title detection.

### Tests
- Expanded automated test suite to 24 tests covering language config validation, live ZH/EN desktop switching, SMTC track formatting, priority fallback, and clean helper shutdown.

## [2.1.4] - 2026-12-23

### Fixed
- Pin the **Save Settings** button (`💾 保存设置并立即生效`) to the bottom of the desktop Settings tab and wrap the settings fields in a scrollable container with dynamic drawer height, preventing the button and AFK/hybrid controls from being clipped on high-DPI displays.
- Bind `Enter` on single-line settings inputs (including AFK message) to save immediately.

### Tests
- Added `test_settings_save_button_visible_and_persists_afk_message` verifying save button visibility inside the drawer and AFK message persistence (21 tests total).

## [2.1.3] - 2026-12-22

### Fixed
- Check the single-instance mutex before starting the background OSC ticker thread, stop the engine cleanly on duplicate launch, and display the configured `chatHotkey` in the already-running dialog.
- Replace the 10-item slice in the desktop quick-phrase drawer with a scrollable container so adding 11+ phrases remains visible and accessible.
- Fix Win32 `GetMessageW` loop termination (`> 0`) and surface global hotkey registration conflicts on the status pill, drawer banner, and settings save dialog.
- Write `mutebox_config.json` atomically via temporary file + `fsync` + `os.replace` to prevent config corruption on unexpected shutdown.
- Harden static file path checks with `os.path.commonpath`, validate `/api/config` field types and ranges (returning `400` JSON on invalid input), restrict CORS to trusted local/GitHub Pages/LAN origins, and remove the stray empty `3.8` file from the repository root.

### Changed
- Buffer rapid manual chat sends during VRChat's 1.65s OSC rate-limit window and flush automatically when cooldown expires.
- Trigger immediate status/AFK refresh after toggling AFK, enabling ticker, or editing status templates.
- Stop `/chatbox/typing` immediately when clearing desktop chat bar text, upgrade the desktop phrase editor to a multi-line `Text` box with live `0/144` counter and ID-based saving, and clamp/drag overlays across Win32 virtual multi-monitor bounds.
- Upgrade the Web panel with dynamic version display, DOM-safe OSC log rendering, multi-client config sync, and automatic disconnect fallback on backend shutdown.
- Expand desktop music player detection (`VLC`, `LX Music`, `YesPlayMusic`, `PotPlayer`) and title suffix cleanup.

### Tests
- Expanded automated test suite to 20 tests covering atomic config writes, path traversal/CORS/API validation, hotkey conflicts, scrollable phrases, rate-limited chat flushing, immediate AFK refresh, multi-line editing, and multi-monitor clamping.

## [2.1.2] - 2026-12-19

### Added
- Edit a quick phrase’s label and message directly in the Windows overlay or Web panel. Save changes in place or cancel without sending a message.
- Preserve the phrase ID, category, list position and Alt+1 through Alt+8 assignments. Existing configuration files need no migration.
- Added a desktop regression test covering cancellation, saving, hotkey dispatch and reloading the saved phrase.

## [2.1.1] - 2026-12-19

### Changed
- Run music and foreground detection only when templates or visible controls need them.
- Reuse the last player window while checking its owner and refreshing track titles. Rescan on invalidation, foreground changes and periodic expiry.
- Skip unchanged desktop widget updates and Web list rebuilds.
- Coalesce typing notifications on desktop and Web while preserving idle and submit handling.

### Tests
- Added regression coverage for sensor demand, player replacement and sustained typing.

## [2.1.0] - 2026-12-17

### Added
- **Standalone Zero-Python Windows `.exe` Automated Cloud Build (`VRC-MuteBox.exe`)**:
  - Added `vrc_mutebox/paths.py` separating bundled PyInstaller `_MEIPASS` resources from portable writable user data (`mutebox_config.json` saved alongside `VRC-MuteBox.exe`, with `%APPDATA%\VRC-MuteBox` fallback).
  - Added `scripts/build_exe.py` with automatic Windows PE `VSVersionInfo` metadata injection, embedded `mutebox.ico` icon, and post-compile `VRC-MuteBox.exe --self-test` binary verification.
  - Upgraded `.github/workflows/ci.yml` to run on `windows-latest`, automatically compile `VRC-MuteBox.exe` & `VRC-MuteBox-Windows-x64.zip`, and attach them directly to GitHub Releases.

## [2.0.2] - 2026-12-16

### Changed
- Changed default Quick Chat Bar hotkey from `Alt+Z` back to **`Alt+Q`** to avoid conflicting with NVIDIA GeForce Experience / ShadowPlay In-Game Overlay (`Alt+Z`), and added native Windows `.ico` icon (`icons/mutebox.ico`).

## [2.0.1] - 2026-12-16

### Fixed
- Rewrote `start_windows.bat` using pure 7-bit ASCII and strict `CRLF` line endings to eliminate `cmd.exe` CP936/UTF-8 byte-offset corruption on Chinese Windows.

## [2.0.0] - 2026-12-16

### Added
- **Native Zero-Dependency PC Desktop Floating Overlay (`vrc_mutebox/overlay.py`)**:
  - **Always-on-Top Mini Status Pill**: Sleek translucent draggable dark capsule at the corner of the screen displaying your live VRChat overhead bubble text in real time (no mirror needed to check what's above your head!).
  - **`Alt+Z` Spotlight Quick Chat Bar + Automatic Focus Return to VRChat**: Press `Alt+Z` (customizable) anytime inside PC VRChat to summon a bottom-center translucent typing bar with 1-click Kaomoji chips and `/chatbox/typing` sync; pressing `Enter` sends the bubble and **automatically hands keyboard & mouse focus straight back to `VRChat.exe`** so `WASD` movement continues uninterrupted.
  - **`Alt+1` .. `Alt+8` In-Game Blind Quick Phrases & `Alt+M` / `Alt+K` Hotkeys**: Trigger favorite Mute phrases, toggle music/status rotation (`Alt+M`), or toggle AFK mode (`Alt+K`) via EAC-safe Win32 `RegisterHotKey` without opening any window.
  - **Floating Control Drawer**: Expandable compact dark drawer anchored right under the status capsule to click/manage phrases, edit templates, adjust opacity, and change hotkeys — **completely eliminating the need to open a web browser**.
- **Silent Windowless Windows Launcher (`start_windows.bat`)**:
  - Uses `pyw -3` / `pythonw.exe` so double-clicking `start_windows.bat` leaves zero black CMD console windows on your taskbar (`--web` remains available as an optional CLI flag).

## [1.0.1] - 2026-12-16

### Fixed
- Auto-detected Python 3.8+ via `py -3` when legacy Python 3.4 installations exist on `PATH`, enabled status ticker by default, and added CORS local bridge + mirror visibility guidance.

## [1.0.0] - 2026-12-16

### Added
- Initial release with pure-stdlib OSC 1.0 UDP encoder/decoder, Win32 music player & privacy-safe foreground app sensors, priority chat hold + dual-line hybrid ticker, and Web UI simulator.
