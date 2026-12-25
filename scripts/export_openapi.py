"""Export the FastAPI OpenAPI document to web/openapi.json (ADR-0016).

Usage: uv run python scripts/export_openapi.py [--check]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from composition.app import create_app  # noqa: E402
from core.settings import Settings  # noqa: E402

TARGET = ROOT / "web" / "openapi.json"


def render() -> str:
    app = create_app(Settings(app_version="0.0.0", environment="test", _env_file=None))
    return json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if web/openapi.json is stale")
    args = parser.parse_args(argv)
    doc = render()
    if args.check:
        current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
        if current != doc:
            print("web/openapi.json is stale; run scripts/export_openapi.py", file=sys.stderr)
            return 1
        print("OK: web/openapi.json is current")
        return 0
    TARGET.write_text(doc, encoding="utf-8")
    print(f"wrote {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
