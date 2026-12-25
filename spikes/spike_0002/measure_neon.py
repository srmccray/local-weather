"""SPIKE-0002: measure the composite strategy's database half on a throwaway Neon branch.

Usage: uv run python spikes/spike_0002/measure_neon.py <project-id>
Creates branch ``spike-0002`` (deleted at the end), never prints credentials.
"""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

sys.path.insert(0, str(Path(__file__).parent))
from harness import history_query_ms, simulate, sizes, summary  # noqa: E402

from observations.migrate import upgrade  # noqa: E402
from observations.store import ObservationStore  # noqa: E402

HERE = Path(__file__).parent


def neon(*args: str) -> dict | list | str:
    out = subprocess.run(["neon", *args], capture_output=True, text=True, check=True).stdout
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return out.strip()


def asyncpg_url(libpq: str) -> str:
    base, _, _query = libpq.partition("?")
    return base.replace("postgresql://", "postgresql+asyncpg://", 1) + "?ssl=require"


def endpoint_state(project: str, endpoint: str) -> str:
    data = neon("api", f"/projects/{project}/endpoints/{endpoint}")
    return str(data["endpoint"]["current_state"])  # type: ignore[index]


def suspend(project: str, endpoint: str) -> None:
    neon("api", "-X", "POST", f"/projects/{project}/endpoints/{endpoint}/suspend")
    for _ in range(60):
        if endpoint_state(project, endpoint) in {"idle", "suspended"}:
            return
        time.sleep(1)
    raise RuntimeError("endpoint did not suspend")


async def cold_sample(url: str, project: str, endpoint: str) -> tuple[float, float]:
    """Wake latency (connect + SELECT 1) and a cold history query, each after a suspend."""
    suspend(project, endpoint)
    engine = create_async_engine(url, poolclass=NullPool)
    began = time.perf_counter()
    async with engine.connect() as conn:
        await conn.execute(sa.text("SELECT 1"))
    wake = (time.perf_counter() - began) * 1000
    await engine.dispose()
    suspend(project, endpoint)
    engine = create_async_engine(url, poolclass=NullPool)
    cold_history = await history_query_ms(engine)
    await engine.dispose()
    return wake, cold_history


async def main(project: str, days: int) -> dict[str, object]:
    created = neon("branches", "create", "--project-id", project, "--name", "spike-0002", "--output", "json")
    branch = created["branch"]["id"]  # type: ignore[index]
    endpoint = created["endpoints"][0]["id"]  # type: ignore[index]
    try:
        libpq = str(
            neon("connection-string", "spike-0002", "--project-id", project,
                 "--database-name", "weather", "--role-name", "weather_owner")
        )
        url = asyncpg_url(libpq)
        await asyncio.to_thread(upgrade, url)
        store = ObservationStore(create_async_engine(url, pool_pre_ping=True))
        load = await simulate(store, days)
        size = await sizes(store.engine)
        warm = [await history_query_ms(store.engine) for _ in range(50)]
        await store.dispose()
        wakes, cold = [], []
        for _ in range(8):
            w, c = await cold_sample(url, project, endpoint)
            wakes.append(w)
            cold.append(c)
        return {
            "days_simulated": days,
            "batches": load.batches,
            "batch_write": summary(load.batch_ms),
            "sizes_bytes": size,
            "history_warm": summary(warm),
            "wake_connect": summary(wakes),
            "history_cold": summary(cold),
            "client": "laptop (Whidbey Island) -> aws-us-east-1; Lambda in-region would be faster",
        }
    finally:
        neon("branches", "delete", branch, "--project-id", project)


if __name__ == "__main__":
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    result = asyncio.run(main(sys.argv[1], days))
    (HERE / "neon_results.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
