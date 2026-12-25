"""Draw the PWA icons (TASK-0020) with the standard library only, deterministically.

The glyph is a sun over two waves on the day accent (#0b6aa2). `any` icons fill a rounded
square. `maskable` icons fill the whole square, with the glyph inside the central 80%
safe zone. Run with --check to verify that the committed files match.

    uv run python scripts/build_icons.py [--check]
"""

from __future__ import annotations

import math
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "web" / "public" / "icons"
ACCENT = (0x0B, 0x6A, 0xA2)
SUN = (0xFF, 0xD1, 0x66)
WAVE = (0xFF, 0xFF, 0xFF)
SAMPLES = 3  # per axis, for antialiasing
FILES = {
    "icon-192.png": (192, False),
    "icon-512.png": (512, False),
    "icon-maskable-512.png": (512, True),
    "apple-touch-icon.png": (180, True),
}


def _glyph(x: float, y: float) -> tuple[int, int, int] | None:
    """The glyph in unit coordinates centred on 0.5, inside a radius of 0.4 (the safe zone)."""
    for i, base in enumerate((0.6, 0.71)):
        crest = base + 0.025 * math.sin((x - 0.1 * i) * 2 * math.pi * 3)
        if 0.26 <= x <= 0.74 and crest <= y <= crest + 0.06:
            return WAVE
    if math.hypot(x - 0.5, y - 0.42) <= 0.17:
        return SUN
    return None


def _inside_rounded(x: float, y: float, radius: float = 0.18) -> bool:
    cx = min(max(x, radius), 1 - radius)
    cy = min(max(y, radius), 1 - radius)
    return math.hypot(x - cx, y - cy) <= radius


def pixels(size: int, maskable: bool) -> bytes:
    """RGBA rows, each prefixed with PNG filter byte 0."""
    out = bytearray()
    n = SAMPLES * SAMPLES
    for py in range(size):
        out.append(0)
        for px in range(size):
            r = g = b = a = 0
            for sy in range(SAMPLES):
                for sx in range(SAMPLES):
                    x = (px + (sx + 0.5) / SAMPLES) / size
                    y = (py + (sy + 0.5) / SAMPLES) / size
                    if not maskable and not _inside_rounded(x, y):
                        continue
                    colour = _glyph(x, y) or ACCENT
                    r, g, b, a = r + colour[0], g + colour[1], b + colour[2], a + 255
            if a:
                cov = a // 255
                out += bytes((r // cov, g // cov, b // cov, a // n))
            else:
                out += b"\0\0\0\0"
    return bytes(out)


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def png(size: int, maskable: bool = False) -> bytes:
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    body = zlib.compress(pixels(size, maskable), 9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", body)
        + _chunk(b"IEND", b"")
    )


def main(check: bool) -> int:
    stale = []
    for name, (size, maskable) in FILES.items():
        data, path = png(size, maskable), ROOT / name
        if check:
            if not path.exists() or path.read_bytes() != data:
                stale.append(name)
        else:
            ROOT.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    if stale:
        print(f"stale icons: {', '.join(stale)}; run scripts/build_icons.py")
        return 1
    print("OK: icons are current" if check else f"wrote {len(FILES)} icons to {ROOT}")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
