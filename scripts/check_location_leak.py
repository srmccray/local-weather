"""Fail if the configured precise home location appears in any tracked file (ADR-0021).

Reads HOME_LAT / HOME_LON (and optional HOME_ADDRESS) from the environment or a
git-ignored .env. A coordinate counts as leaked when it appears with 4 or more
decimals (~11 m). With no precise location configured, the check is skipped.

Usage: uv run python scripts/check_location_leak.py [--root PATH]
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOWN_LEVEL = {"48.09", "-122.58"}
LEAK_DECIMALS = 4


def read_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and not key.startswith("#"):
            values[key.strip()] = value.strip().strip("'\"")
    return values


def coordinate_pattern(raw: str) -> re.Pattern[str] | None:
    """Match the coordinate at >= LEAK_DECIMALS decimals, rounded or truncated, any sign."""
    text = raw.strip().lstrip("+-")
    whole, _, frac = text.partition(".")
    if not whole.isdigit() or not frac.isdigit() or len(frac) < LEAK_DECIMALS:
        return None
    truncated = f"{whole}.{frac[:LEAK_DECIMALS]}"
    rounded = f"{round(float(text), LEAK_DECIMALS):.{LEAK_DECIMALS}f}"
    prefixes = "|".join(re.escape(p) for p in sorted({truncated, rounded}))
    return re.compile(rf"(?<![\d.])(?:{prefixes})\d*")


def build_patterns(config: dict[str, str]) -> list[re.Pattern[str]]:
    patterns = []
    for key in ("HOME_LAT", "HOME_LON"):
        raw = config.get(key, "")
        if raw and raw not in TOWN_LEVEL and (pattern := coordinate_pattern(raw)):
            patterns.append(pattern)
    address = config.get("HOME_ADDRESS", "").strip()
    if address:
        patterns.append(re.compile(re.escape(address), re.IGNORECASE))
    return patterns


def tracked_files(root: Path) -> list[Path]:
    out = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True
    ).stdout
    return [root / name for name in out.decode().split("\0") if name]


def find_leaks(root: Path, patterns: list[re.Pattern[str]]) -> list[str]:
    leaks = []
    for path in tracked_files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue
        if any(p.search(text) for p in patterns):
            leaks.append(str(path.relative_to(root)))
    return leaks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    config = {**read_dotenv(root / ".env"), **os.environ}
    patterns = build_patterns(config)
    if not patterns:
        print("SKIP: no precise HOME_LAT/HOME_LON configured; nothing to check")
        return 0
    leaks = find_leaks(root, patterns)
    for name in leaks:
        print(f"LEAK: precise home location found in {name}", file=sys.stderr)
    if leaks:
        return 1
    print("OK: precise home location absent from tracked files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
