"""SPIKE-0002 harness: 30 simulated days of hourly collector batches against a database.

Throwaway spike code (not production). Observations go through the real
``ObservationStore`` (the production write path); forecast vintages use a scratch
table that models TASK-0012/0034 (one 156-period hourly forecast per hour, pruned to
6-hourly vintages after 48 h). Read models and raw payloads live in S3 under the
composite strategy, so they are not part of the database load.
"""

from __future__ import annotations

import asyncio
import math
import random
import statistics
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from observations.aggregate import ObservationKey, ObservationRecord, ObservationValues
from observations.store import ObservationStore

STATIONS = ("K0S9", "KNUW", "KPAE")
OBS_PER_HOUR = 3  # NWS ASOS/AWOS report about every 20 minutes
FORECAST_PERIODS = 156  # NWS hourly forecast horizon
KEEP_ALL_HOURS = 48
START = datetime(2026, 11, 24, tzinfo=UTC)

FORECAST_DDL = """
CREATE TABLE IF NOT EXISTS spike_forecast_periods (
    gridpoint VARCHAR(16) NOT NULL,
    issued_at TIMESTAMPTZ NOT NULL,
    valid_at TIMESTAMPTZ NOT NULL,
    temperature_c DOUBLE PRECISION,
    wind_speed_ms DOUBLE PRECISION,
    wind_dir_deg DOUBLE PRECISION,
    precip_probability_pct DOUBLE PRECISION,
    sky_cover_pct DOUBLE PRECISION,
    short_forecast TEXT,
    PRIMARY KEY (gridpoint, issued_at, valid_at)
)
"""

HISTORY_SQL = """
SELECT date_trunc('day', observed_at) AS day,
       min(temperature_c), max(temperature_c), avg(temperature_c), max(wind_gust_ms)
FROM observations
WHERE station = :station AND observed_at >= :since
GROUP BY 1 ORDER BY 1
"""


def observation(station: str, at: datetime, rng: random.Random) -> ObservationRecord:
    hour = at.hour + at.minute / 60
    temp = 6 + 4 * math.sin((hour - 9) / 24 * 6.283) + rng.gauss(0, 0.6)
    return ObservationRecord(
        key=ObservationKey(source="nws", station=station, observed_at=at),
        values=ObservationValues(
            temperature_c=round(temp, 1),
            dewpoint_c=round(temp - rng.uniform(0.5, 4), 1),
            humidity_pct=round(rng.uniform(70, 98), 1),
            wind_speed_ms=round(abs(rng.gauss(3, 2)), 1),
            wind_gust_ms=round(abs(rng.gauss(6, 3)), 1) if rng.random() < 0.4 else None,
            wind_dir_deg=float(rng.randrange(0, 360, 10)),
            pressure_hpa=round(rng.gauss(1013, 8), 1),
            sea_level_pressure_hpa=round(rng.gauss(1014, 8), 1),
            visibility_m=16090.0,
            precip_last_hour_mm=round(rng.expovariate(4), 1) if rng.random() < 0.3 else 0.0,
            description=rng.choice(["Cloudy", "Light Rain", "Mostly Cloudy", "Fog"]),
            qc=(("temperature_c", "V"), ("pressure_hpa", "V")),
        ),
        fetched_at=at + timedelta(minutes=5),
    )


def hourly_batch(hour: datetime, rng: random.Random) -> list[ObservationRecord]:
    """This hour's observations plus the previous hour's (re-fetched, mostly unchanged)."""
    records = []
    for station in STATIONS:
        for back in range(2 * OBS_PER_HOUR):
            at = hour - timedelta(minutes=20 * back)
            records.append(observation(station, at, random.Random(f"{station}{at}")))
    return records


def forecast_rows(issued: datetime, rng: random.Random) -> list[dict[str, object]]:
    return [
        {
            "gridpoint": "SEW/121,92",
            "issued_at": issued,
            "valid_at": issued + timedelta(hours=h),
            "temperature_c": round(rng.gauss(7, 3), 1),
            "wind_speed_ms": round(abs(rng.gauss(4, 2)), 1),
            "wind_dir_deg": float(rng.randrange(0, 360, 10)),
            "precip_probability_pct": float(rng.randrange(0, 100, 5)),
            "sky_cover_pct": float(rng.randrange(0, 100, 5)),
            "short_forecast": rng.choice(["Rain", "Cloudy", "Chance Rain", "Partly Sunny"]),
        }
        for h in range(FORECAST_PERIODS)
    ]


async def write_forecast(engine: AsyncEngine, issued: datetime, rng: random.Random) -> None:
    table = sa.table(
        "spike_forecast_periods",
        *(sa.column(c) for c in forecast_rows(issued, rng)[0]),
    )
    async with engine.begin() as conn:
        await conn.execute(sa.insert(table), forecast_rows(issued, rng))
        # TASK-0034 pruning: after 48 h keep only the 00/06/12/18 UTC vintages.
        await conn.execute(
            sa.text(
                "DELETE FROM spike_forecast_periods WHERE issued_at < :cutoff "
                "AND extract(hour from issued_at AT TIME ZONE 'UTC')::int % 6 <> 0"
            ),
            {"cutoff": issued - timedelta(hours=KEEP_ALL_HOURS)},
        )


@dataclass
class LoadResult:
    batches: int
    batch_ms: list[float]


async def simulate(store: ObservationStore, days: int, seed: int = 7) -> LoadResult:
    rng = random.Random(seed)
    async with store.engine.begin() as conn:
        await conn.execute(sa.text(FORECAST_DDL))
    timings = []
    for i in range(days * 24):
        hour = START + timedelta(hours=i)
        began = time.perf_counter()
        await store.record_observations("nws", hourly_batch(hour, rng))
        await write_forecast(store.engine, hour, rng)
        timings.append((time.perf_counter() - began) * 1000)
    return LoadResult(batches=days * 24, batch_ms=timings)


async def sizes(engine: AsyncEngine) -> dict[str, int]:
    async with engine.connect() as conn:
        rows = await conn.execute(
            sa.text(
                "SELECT relname, pg_total_relation_size(c.oid) FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'public' AND c.relkind = 'r'"
            )
        )
        out = {name: int(size) for name, size in rows}
        out["_database"] = int(
            (await conn.execute(sa.text("SELECT pg_database_size(current_database())"))).scalar_one()
        )
        out["_observation_rows"] = int(
            (await conn.execute(sa.text("SELECT count(*) FROM observations"))).scalar_one()
        )
        out["_forecast_rows"] = int(
            (await conn.execute(sa.text("SELECT count(*) FROM spike_forecast_periods"))).scalar_one()
        )
    return out


async def history_query_ms(engine: AsyncEngine) -> float:
    began = time.perf_counter()
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                sa.text(HISTORY_SQL), {"station": "K0S9", "since": START}
            )
        ).all()
    assert rows, "history query returned nothing"
    return (time.perf_counter() - began) * 1000


async def sample(fn: Callable[[], Awaitable[float]], n: int) -> list[float]:
    return [await fn() for _ in range(n)]


def summary(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)
    p95 = ordered[max(0, round(0.95 * len(ordered)) - 1)]
    return {
        "n": len(values),
        "p50_ms": round(statistics.median(ordered), 1),
        "p95_ms": round(p95, 1),
        "max_ms": round(ordered[-1], 1),
    }


def run(coro: Awaitable[object]) -> object:
    return asyncio.get_event_loop().run_until_complete(coro)
