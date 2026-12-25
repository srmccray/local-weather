"""Apply Alembic migrations to DATABASE_URL (or --url). Usage: uv run python scripts/migrate.py"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from core.settings import Settings  # noqa: E402
from observations.migrate import upgrade  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="SQLAlchemy async URL; defaults to DATABASE_URL")
    args = parser.parse_args(argv)
    upgrade(args.url or Settings().database_url)
    print("OK: migrations at head")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
