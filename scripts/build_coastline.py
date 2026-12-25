"""Build ``web/src/radar/coast.json``, the radar card's static coastline (TASK-0023).

One-off generator. It reads a pinned Natural Earth 10 m land release (public domain),
checks its SHA-256, clips it to the Whidbey view, simplifies it, and writes compact
JSON. The output is committed; nothing is fetched at runtime.

    uv run python scripts/build_coastline.py [path/to/ne_10m_land.geojson]

Without a path it downloads the pinned file from GitHub.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
import urllib.request
from collections.abc import Sequence
from pathlib import Path

COMMIT = "ca96624a56bd078437bca8184e78163e5039ad19"
URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
    f"{COMMIT}/geojson/ne_10m_land.geojson"
)
SHA256 = "1ac90796408bc6ad6911d69448485d3c4dbf2190370080368a09976e1c9f7416"
#: west, south, east, north: the radar crop around Whidbey Island.
BBOX = (-123.2, 47.6, -121.9, 48.6)
#: Douglas-Peucker tolerance in degrees (about 150 m), and output precision.
TOLERANCE = 0.0015
DIGITS = 4
OUT = Path(__file__).resolve().parents[1] / "web" / "src" / "radar" / "coast.json"

Point = tuple[float, float]


def clip(ring: Sequence[Point], bbox: Sequence[float] = BBOX) -> list[Point]:
    """Sutherland-Hodgman: ``ring`` clipped to the rectangle ``bbox``."""
    west, south, east, north = bbox
    edges = (
        (lambda p: p[0] >= west, lambda a, b: _at_x(a, b, west)),
        (lambda p: p[0] <= east, lambda a, b: _at_x(a, b, east)),
        (lambda p: p[1] >= south, lambda a, b: _at_y(a, b, south)),
        (lambda p: p[1] <= north, lambda a, b: _at_y(a, b, north)),
    )
    out = list(ring)
    for inside, cross in edges:
        points, out = out, []
        for i, current in enumerate(points):
            previous = points[i - 1]
            if inside(current):
                if not inside(previous):
                    out.append(cross(previous, current))
                out.append(current)
            elif inside(previous):
                out.append(cross(previous, current))
    return out


def _at_x(a: Point, b: Point, x: float) -> Point:
    t = (x - a[0]) / (b[0] - a[0])
    return (x, a[1] + t * (b[1] - a[1]))


def _at_y(a: Point, b: Point, y: float) -> Point:
    t = (y - a[1]) / (b[1] - a[1])
    return (a[0] + t * (b[0] - a[0]), y)


def simplify(points: Sequence[Point], tolerance: float = TOLERANCE) -> list[Point]:
    """Douglas-Peucker on an open polyline (iterative, so long rings cannot recurse deep)."""
    if len(points) < 3:
        return list(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        (ax, ay), (bx, by) = points[first], points[last]
        length = math.hypot(bx - ax, by - ay)
        worst, index = 0.0, -1
        for i in range(first + 1, last):
            px, py = points[i]
            if length == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                d = abs((bx - ax) * (ay - py) - (ax - px) * (by - ay)) / length
            if d > worst:
                worst, index = d, i
        if worst > tolerance and index > 0:
            keep[index] = True
            stack += [(first, index), (index, last)]
    return [p for p, k in zip(points, keep, strict=True) if k]


def rings(geojson: dict) -> list[list[Point]]:
    out = []
    for feature in geojson["features"]:
        geometry = feature["geometry"]
        polygons = (
            [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
        )
        for polygon in polygons:
            out += [[(float(x), float(y)) for x, y, *_ in ring] for ring in polygon]
    return out


def build(geojson: dict) -> dict:
    west, south, east, north = BBOX
    shapes = []
    for ring in rings(geojson):
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        if max(xs) < west or min(xs) > east or max(ys) < south or min(ys) > north:
            continue
        clipped = clip(ring)
        if len(clipped) < 3:
            continue
        closed = [*clipped, clipped[0]]
        small = simplify(closed)[:-1]
        rounded = [[round(x, DIGITS), round(y, DIGITS)] for x, y in small]
        if len(rounded) >= 3:
            shapes.append(rounded)
    return {
        "source": f"Natural Earth 10m land (public domain), {URL}",
        "sha256": SHA256,
        "bbox": list(BBOX),
        "rings": shapes,
    }


def main(argv: Sequence[str]) -> None:
    raw = Path(argv[0]).read_bytes() if argv else urllib.request.urlopen(URL).read()  # noqa: S310
    digest = hashlib.sha256(raw).hexdigest()
    if digest != SHA256:
        raise SystemExit(f"ne_10m_land.geojson SHA-256 {digest} != pinned {SHA256}")
    text = json.dumps(build(json.loads(raw)), separators=(",", ":"))
    OUT.write_text(text + "\n")
    print(f"wrote {OUT.name}: {len(text)} bytes")


if __name__ == "__main__":
    main(sys.argv[1:])
