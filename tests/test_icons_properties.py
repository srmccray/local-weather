"""The PWA icons (TASK-0020): valid PNGs, glyph inside the maskable safe zone, reproducible."""

from __future__ import annotations

import math
import struct
import subprocess
import sys
import zlib
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_icons  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def decode(data: bytes) -> tuple[int, int, list[bytes]]:
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, chunks = 8, {}
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind, body = data[pos + 4 : pos + 8], data[pos + 8 : pos + 8 + length]
        (crc,) = struct.unpack(">I", data[pos + 8 + length : pos + 12 + length])
        assert crc == zlib.crc32(kind + body)
        chunks[kind] = body
        pos += 12 + length
    width, height, depth, colour = struct.unpack(">IIBB", chunks[b"IHDR"][:10])
    assert (depth, colour) == (8, 6)
    raw = zlib.decompress(chunks[b"IDAT"])
    stride = width * 4 + 1
    rows = [raw[i * stride + 1 : (i + 1) * stride] for i in range(height)]
    assert all(raw[i * stride] == 0 for i in range(height))
    return width, height, rows


@settings(max_examples=12, deadline=None)
@given(st.integers(16, 72), st.booleans())
def test_any_size_decodes_to_that_size(size: int, maskable: bool) -> None:
    width, height, rows = decode(build_icons.png(size, maskable))
    assert (width, height) == (size, size) and all(len(r) == size * 4 for r in rows)
    corner = rows[0][:4]
    # Maskable icons are full bleed; `any` icons have transparent rounded corners.
    assert (corner[3] == 255) == maskable


def test_maskable_glyph_stays_in_the_safe_zone() -> None:
    size = 96
    _, _, rows = decode(build_icons.png(size, maskable=True))
    accent = bytes((*build_icons.ACCENT, 255))
    for py, row in enumerate(rows):
        for px in range(size):
            if row[px * 4 : px * 4 + 4] != accent:
                r = math.hypot((px + 0.5) / size - 0.5, (py + 0.5) / size - 0.5)
                assert r <= 0.4 + 1 / size, (px, py)


def test_committed_icons_are_current() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/build_icons.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout
    manifest = (ROOT / "web/public/manifest.webmanifest").read_text()
    for name, (size, _maskable) in build_icons.FILES.items():
        width, _, _ = decode((ROOT / "web/public/icons" / name).read_bytes())
        assert width == size
        if name != "apple-touch-icon.png":
            assert f"/icons/{name}" in manifest
