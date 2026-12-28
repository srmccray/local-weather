"""Local developer entry point (US-0004).

uv run python scripts/dev.py doctor [--json]
uv run python scripts/dev.py up [--db sqlite|postgres] [--offline] [--no-web] [--port 8100]
uv run python scripts/dev.py collect [--db sqlite|postgres] [--offline]
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dev_checks import ROOT, overall_status, report_json, run_checks  # noqa: E402

SQLITE_URL = "sqlite+aiosqlite:///./.local/weather.db"
POSTGRES_URL = "postgresql+asyncpg://weather:weather@127.0.0.1:5433/weather"
#: Vite serves web/public/ at /, so read models land at /data/<name>.json as in prod.
#: The directory is git-ignored (TASK-0031).
READ_MODEL_URL = "file://web/public/data"


def cmd_doctor(args: argparse.Namespace) -> int:
    checks = run_checks()
    if args.json:
        print(report_json(checks))
    else:
        for c in checks:
            print(
                f"[{c.status.upper():4}] {c.name}: {c.detail}"
                + (f"  -> {c.hint}" if c.hint else "")
            )
        print(f"overall: {overall_status(checks)}")
    return 1 if overall_status(checks) == "fail" else 0


def api_env(args: argparse.Namespace) -> dict[str, str]:
    env = dict(os.environ)
    env["ENVIRONMENT"] = env.get("ENVIRONMENT", "local")
    env["PROVIDER_MODE"] = "fixtures" if args.offline else env.get("PROVIDER_MODE", "live")
    configured = env.get("DATABASE_URL", "")
    if args.db == "sqlite":
        env["DATABASE_URL"] = configured if configured.startswith("sqlite") else SQLITE_URL
    else:
        env["DATABASE_URL"] = configured or POSTGRES_URL
    env["READ_MODEL_URL"] = env.get("READ_MODEL_URL") or READ_MODEL_URL
    return env


def cmd_collect(args: argparse.Namespace) -> int:
    """Run the collect job once: due sources, then the read models the web app reads."""
    return run_local_job(args, "collect", migrate=True)


def cmd_nowcast(args: argparse.Namespace) -> int:
    """Run the 15-minute nowcast job once (TASK-0088): nowcast.json, no database."""
    return run_local_job(args, "nowcast", migrate=False)


def run_local_job(args: argparse.Namespace, name: str, *, migrate: bool) -> int:
    (ROOT / ".local").mkdir(exist_ok=True)
    env = api_env(args)
    scripts = Path(__file__).resolve().parent
    if migrate:
        migration = [sys.executable, str(scripts / "migrate.py")]
        subprocess.run(migration, cwd=ROOT, env=env, check=True)
    job = (
        "import json; from composition.jobs import run_job; from core.settings import Settings; "
        f"print(json.dumps(run_job(Settings(), {{'job': '{name}'}})))"
    )
    pythonpath = os.pathsep.join(filter(None, [str(ROOT / "src"), env.get("PYTHONPATH")]))
    return subprocess.run(
        [sys.executable, "-c", job], cwd=ROOT, env={**env, "PYTHONPATH": pythonpath}
    ).returncode


def cmd_up(args: argparse.Namespace) -> int:
    (ROOT / ".local").mkdir(exist_ok=True)
    if args.db == "postgres":
        subprocess.run(
            ["docker", "compose", "-f", str(ROOT / "compose.dev.yml"), "up", "-d", "--wait"],
            check=True,
        )
    env = api_env(args)
    scripts = Path(__file__).resolve().parent
    subprocess.run([sys.executable, str(scripts / "migrate.py")], cwd=ROOT, env=env, check=True)
    if args.seed_week:
        seed = [sys.executable, str(scripts / "seed.py"), "--week"]
        subprocess.run(seed, cwd=ROOT, env=env, check=True)
    api = [sys.executable, "-m", "uvicorn", "composition.app:app", "--app-dir", str(ROOT / "src")]
    api += ["--host", "127.0.0.1", "--port", str(args.port)]
    procs = [subprocess.Popen(api, cwd=ROOT, env=env)]
    if not args.no_web:
        procs.append(subprocess.Popen(["npm", "--prefix", "web", "run", "dev"], cwd=ROOT))
    mode = "fixtures (offline)" if args.offline else "live providers"
    print(f"API :{args.port} · {args.db} · {mode}" + ("" if args.no_web else " · web :5173"))

    def stop(*_: object) -> None:
        for p in procs:
            if p.poll() is None:
                p.terminate()

    signal.signal(signal.SIGTERM, stop)
    try:
        return max(p.wait() for p in procs)
    except KeyboardInterrupt:
        stop()
        return 0
    finally:
        stop()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dev.py", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    doctor = sub.add_parser("doctor", help="check local prerequisites")
    doctor.add_argument("--json", action="store_true")
    doctor.set_defaults(func=cmd_doctor)
    up = sub.add_parser("up", help="start the API (and web) locally")
    up.add_argument("--db", choices=["sqlite", "postgres"], default="sqlite")
    up.add_argument("--offline", action="store_true", help="fixture providers, no outbound network")
    up.add_argument(
        "--seed-week", action="store_true", help="seed 7 days of fixture-derived observations"
    )
    up.add_argument("--no-web", action="store_true", help="start only the API")
    up.add_argument("--port", type=int, default=8100)
    up.set_defaults(func=cmd_up)
    collect = sub.add_parser("collect", help="run the collector once and publish read models")
    collect.add_argument("--db", choices=["sqlite", "postgres"], default="sqlite")
    collect.add_argument(
        "--offline", action="store_true", help="fixture providers, no outbound network"
    )
    collect.set_defaults(func=cmd_collect)
    nowcast = sub.add_parser("nowcast", help="run the rain nowcast once and publish nowcast.json")
    nowcast.add_argument("--db", choices=["sqlite", "postgres"], default="sqlite")
    nowcast.add_argument(
        "--offline", action="store_true", help="fixture providers, no outbound network"
    )
    nowcast.set_defaults(func=cmd_nowcast)
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
