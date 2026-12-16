#!/usr/bin/env python3
"""
Zero-dependency Windows .ico generator for VRC-MuteBox (renders 4x supersampled VRChat speech bubble icon).
"""
import os
import struct
import zlib


def make_png_bytes(width: int, height: int, rgba: bytes) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw_rows = bytearray()
    stride = width * 4
    for y in range(height):
        raw_rows.append(0)
        raw_rows.extend(rgba[y * stride : (y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw_rows), 9))
        + chunk(b"IEND", b"")
    )


def inside_rrect(nx: float, ny: float, x0: float, y0: float, x1: float, y1: float, r: float) -> bool:
    if nx < x0 or nx > x1 or ny < y0 or ny > y1:
        return False
    cx = min(max(nx, x0 + r), x1 - r)
    cy = min(max(ny, y0 + r), y1 - r)
    return (nx - cx) ** 2 + (ny - cy) ** 2 <= r * r


def sample_pixel(nx: float, ny: float):
    if not inside_rrect(nx, ny, 0.05, 0.05, 0.95, 0.95, 0.22):
        return (0, 0, 0, 0)

    # Cyan -> Blue gradient (#06b6d4 -> #2563eb)
    t = (nx + ny) * 0.5
    bg_r = int(6 * (1 - t) + 37 * t)
    bg_g = int(182 * (1 - t) + 99 * t)
    bg_b = int(212 * (1 - t) + 235 * t)

    # Dark speech bubble body + bottom pointer triangle
    in_bubble = inside_rrect(nx, ny, 0.19, 0.22, 0.81, 0.65, 0.14)
    in_tail = (0.64 <= ny <= 0.76) and (abs(nx - 0.50) <= 0.09 * (1.0 - (ny - 0.64) / 0.12))

    if in_bubble or in_tail:
        # Three glowing dots inside speech bubble
        for dx, col in ((0.36, (34, 211, 238, 255)), (0.50, (56, 189, 248, 255)), (0.64, (251, 191, 36, 255))):
            if (nx - dx) ** 2 + (ny - 0.435) ** 2 <= 0.048 ** 2:
                return col
        return (15, 23, 42, 255)

    return (bg_r, bg_g, bg_b, 255)


def render_size(size: int) -> bytes:
    ss = 3
    buf = bytearray(size * size * 4)
    idx = 0
    for y in range(size):
        for x in range(size):
            ar = ag = ab = aa = 0
            for sy in range(ss):
                ny = (y + (sy + 0.5) / ss) / size
                for sx in range(ss):
                    nx = (x + (sx + 0.5) / ss) / size
                    r, g, b, a = sample_pixel(nx, ny)
                    ar += r * a
                    ag += g * a
                    ab += b * a
                    aa += a
            samples = ss * ss
            oa = aa // samples
            if oa > 0:
                buf[idx] = min(255, ar // aa)
                buf[idx + 1] = min(255, ag // aa)
                buf[idx + 2] = min(255, ab // aa)
                buf[idx + 3] = oa
            idx += 4
    return make_png_bytes(size, size, bytes(buf))


def build_ico(out_path: str) -> None:
    sizes = (32, 64, 128)
    png_blobs = [render_size(s) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = bytearray()
    for sz, blob in zip(sizes, png_blobs):
        w_byte = 0 if sz >= 256 else sz
        entries.extend(struct.pack("<BBBBHHII", w_byte, w_byte, 0, 0, 1, 32, len(blob), offset))
        offset += len(blob)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(header + bytes(entries) + b"".join(png_blobs))


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ico_file = os.path.join(root, "icons", "mutebox.ico")
    build_ico(ico_file)
    print(f"Generated {ico_file}")
