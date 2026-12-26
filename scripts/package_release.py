#!/usr/bin/env python3
"""
Packages a clean portable release archive of VRC-MuteBox into dist/vrc-mutebox-v<version>.zip.
"""
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from vrc_mutebox.engine import VERSION

INCLUDE_FILES = [
    "LICENSE",
    "CHANGELOG.md",
    "README.md",
    "README_EN.md",
    "vrc_mutebox.py",
    "start_windows.bat",
    "icons/logo.svg",
    "icons/mutebox.ico",
    "vrc_mutebox/__init__.py",
    "vrc_mutebox/i18n.py",
    "vrc_mutebox/paths.py",
    "vrc_mutebox/osc.py",
    "vrc_mutebox/sensors.py",
    "vrc_mutebox/engine.py",
    "vrc_mutebox/overlay.py",
    "vrc_mutebox/server.py",
    "web/index.html",
    "web/app.css",
    "web/app.js",
    "demo/index.html",
]


def main() -> int:
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dist_dir = os.path.join(root_dir, "dist")
    os.makedirs(dist_dir, exist_ok=True)
    zip_path = os.path.join(dist_dir, f"vrc-mutebox-v{VERSION}.zip")

    count = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in INCLUDE_FILES:
            abs_p = os.path.join(root_dir, rel)
            if not os.path.isfile(abs_p):
                raise FileNotFoundError(f"Missing required release file: {rel}")
            if rel.endswith(".bat"):
                with open(abs_p, "rb") as bf:
                    bat_bytes = bf.read().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                zf.writestr(f"vrc-mutebox/{rel}", bat_bytes)
            else:
                zf.write(abs_p, arcname=f"vrc-mutebox/{rel}")
            count += 1

    print(f"[OK] Packaged {count} files -> {zip_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
