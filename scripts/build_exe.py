#!/usr/bin/env python3
"""
Builds standalone single-file `dist/VRC-MuteBox.exe` and `dist/VRC-MuteBox-Windows-x64.zip`
using PyInstaller on Windows (executed automatically by GitHub Actions `windows-latest`).
"""
from __future__ import annotations

import os
import subprocess
import sys
import zipfile

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from vrc_mutebox.engine import VERSION  # noqa: E402


def generate_pe_version_file(out_path: str, version_str: str) -> None:
    parts = [int(x) for x in version_str.split(".")[:3] if x.isdigit()]
    while len(parts) < 4:
        parts.append(0)
    v_tuple = tuple(parts[:4])

    content = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={v_tuple},
    prodvers={v_tuple},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        '040904B0',
        [
          StringStruct('CompanyName', 'VRC-MuteBox Open Source'),
          StringStruct('FileDescription', 'VRC-MuteBox - VRChat PC Floating OSC Chatbox Overlay'),
          StringStruct('FileVersion', '{version_str}'),
          StringStruct('InternalName', 'VRC-MuteBox'),
          StringStruct('LegalCopyright', 'MIT License'),
          StringStruct('OriginalFilename', 'VRC-MuteBox.exe'),
          StringStruct('ProductName', 'VRC-MuteBox'),
          StringStruct('ProductVersion', '{version_str}')
        ]
      )
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)


def main() -> int:
    if sys.platform != "win32":
        print("ERROR: scripts/build_exe.py must run on Windows.", file=sys.stderr)
        return 1

    build_dir = os.path.join(ROOT_DIR, "build")
    dist_dir = os.path.join(ROOT_DIR, "dist")
    version_file = os.path.join(build_dir, "version_info.txt")
    generate_pe_version_file(version_file, VERSION)

    ico_path = os.path.join(ROOT_DIR, "icons", "mutebox.ico")
    entry_script = os.path.join(ROOT_DIR, "vrc_mutebox.py")

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "VRC-MuteBox",
        "--icon",
        ico_path,
        "--version-file",
        version_file,
        "--add-data",
        f"{os.path.join(ROOT_DIR, 'icons')};icons",
        "--add-data",
        f"{os.path.join(ROOT_DIR, 'web')};web",
        entry_script,
    ]
    print("[1/3] Running PyInstaller:", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT_DIR, check=True)

    exe_path = os.path.join(dist_dir, "VRC-MuteBox.exe")
    if not os.path.isfile(exe_path):
        raise FileNotFoundError(f"Expected compiled executable not found: {exe_path}")

    print("[2/3] Running compiled VRC-MuteBox.exe --self-test ...")
    subprocess.run([exe_path, "--self-test"], cwd=dist_dir, check=True)
    print(f"[OK] Self-test passed! Executable size: {os.path.getsize(exe_path):,} bytes")

    zip_bundle = os.path.join(dist_dir, "VRC-MuteBox-Windows-x64.zip")
    with zipfile.ZipFile(zip_bundle, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(exe_path, arcname="VRC-MuteBox/VRC-MuteBox.exe")
        for doc in ("README.md", "README_EN.md", "CHANGELOG.md", "LICENSE"):
            doc_path = os.path.join(ROOT_DIR, doc)
            if os.path.isfile(doc_path):
                zf.write(doc_path, arcname=f"VRC-MuteBox/{doc}")

    print(f"[3/3] Packaged Windows standalone bundle -> {zip_bundle}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
