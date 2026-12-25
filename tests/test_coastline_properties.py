"""The radar card's committed coastline and its one-off generator (TASK-0023)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from scripts.build_coastline import BBOX, OUT, SHA256, TOLERANCE, build, clip, simplify

#: The committed coast.json; regenerating it means updating this pin.
COAST_SHA256 = "ab58ee65e6d43feb4946c20ee06d7e631db7ddb7d83a23883f328858d0a6ffd2"
WEST, SOUTH, EAST, NORTH = BBOX

lons = st.floats(-124.5, -120.5, allow_nan=False)
lats = st.floats(47.0, 49.2, allow_nan=False)
rings = st.lists(st.tuples(lons, lats), min_size=3, max_size=40)


def inside(lon: float, lat: float, shapes: list[list[list[float]]]) -> bool:
    """Even-odd point in polygon, as the SVG fill draws it."""
    hit = False
    for ring in shapes:
        for (x1, y1), (x2, y2) in zip([ring[-1], *ring[:-1]], ring, strict=True):
            if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                hit = not hit
    return hit


def test_the_committed_coastline_is_pinned_and_in_bounds() -> None:
    raw = Path(OUT).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == COAST_SHA256
    assert len(raw) < 30_000
    doc = json.loads(raw)
    assert doc["sha256"] == SHA256 and doc["bbox"] == list(BBOX)
    assert "public domain" in doc["source"]
    for ring in doc["rings"]:
        assert len(ring) >= 3
        assert all(WEST <= x <= EAST and SOUTH <= y <= NORTH for x, y in ring)


def test_the_coastline_separates_land_from_water() -> None:
    shapes = json.loads(Path(OUT).read_text())["rings"]
    land = {
        "Greenbank": (-122.58, 48.09),
        "Camano Island": (-122.48, 48.18),
        "Port Townsend": (-122.775, 48.115),
        "Marrowstone Island": (-122.69, 48.05),
    }
    water = {
        "Saratoga Passage": (-122.50, 48.11),
        "Holmes Harbor": (-122.53, 48.05),
        "Admiralty Inlet": (-122.645, 48.03),
        "Puget Sound": (-122.43, 47.75),
    }
    assert {n for n, p in land.items() if not inside(*p, shapes)} == set()
    assert {n for n, p in water.items() if inside(*p, shapes)} == set()


@given(rings)
def test_clipping_stays_in_the_box(ring: list[tuple[float, float]]) -> None:
    for x, y in clip(ring):
        assert WEST - 1e-9 <= x <= EAST + 1e-9 and SOUTH - 1e-9 <= y <= NORTH + 1e-9


@given(st.lists(st.tuples(st.floats(-123.1, -122.0), st.floats(47.7, 48.5)), min_size=3))
def test_clipping_keeps_a_ring_already_inside(ring: list[tuple[float, float]]) -> None:
    assert clip(ring) == ring


@given(rings)
def test_simplifying_keeps_the_ends_and_a_subsequence(ring: list[tuple[float, float]]) -> None:
    small = simplify(ring)
    assert small[0] == ring[0] and small[-1] == ring[-1]
    it = iter(ring)
    assert all(p in it for p in small)  # an order-preserving subset
    assert len(simplify(ring, 0.0)) <= len(ring)


def test_simplifying_drops_points_within_tolerance() -> None:
    line = [(0.0, 0.0), (1.0, TOLERANCE / 2), (2.0, 0.0), (3.0, 1.0)]
    assert simplify(line) == [(0.0, 0.0), (2.0, 0.0), (3.0, 1.0)]
    assert simplify([(0.0, 0.0), (1.0, 1.0)]) == [(0.0, 0.0), (1.0, 1.0)]


def test_build_clips_and_drops_far_rings() -> None:
    square = [[-122.7, 48.0], [-122.5, 48.0], [-122.5, 48.2], [-122.7, 48.2], [-122.7, 48.0]]
    far = [[-100.0, 30.0], [-99.0, 30.0], [-99.0, 31.0], [-100.0, 30.0]]
    straddle = [[-124.0, 48.0], [-122.0, 48.0], [-122.0, 49.0], [-124.0, 48.0]]
    geojson = {
        "features": [
            {"geometry": {"type": "Polygon", "coordinates": [square]}},
            {"geometry": {"type": "MultiPolygon", "coordinates": [[far], [straddle]]}},
        ]
    }
    doc = build(geojson)
    assert doc["rings"][0] == square[:-1]
    assert len(doc["rings"]) == 2
    assert all(WEST <= x <= EAST and SOUTH <= y <= NORTH for x, y in doc["rings"][1])
