"""SPIKE-0002 fallback: the same hourly load on Aurora DSQL (IAM auth, no VPC).

Usage: uv run python spikes/spike_0002/measure_dsql.py <cluster-endpoint> [days]
DSQL has no JSON column type, sequences/SERIAL or foreign keys, so this uses a
DSQL-compatible copy of the schema (qc as TEXT, UUID run ids) and an ON CONFLICT
upsert of the same per-hour batch. Throwaway spike code.
"""

from __future__ import annotations

import asyncio
import json
import random
import sys
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import boto3
import sqlalchemy as sa
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine

sys.path.insert(0, str(Path(__file__).parent))
from harness import FORECAST_DDL, HISTORY_SQL, START, forecast_rows, hourly_batch, summary  # noqa: E402

HERE = Path(__file__).parent
REGION = "us-east-1"
DDL = [
    """CREATE TABLE IF NOT EXISTS observations (
        source VARCHAR(64), station VARCHAR(16), observed_at TIMESTAMPTZ,
        kind VARCHAR(16) NOT NULL DEFAULT 'observed', temperature_c DOUBLE PRECISION,
        dewpoint_c DOUBLE PRECISION, humidity_pct DOUBLE PRECISION, wind_speed_ms DOUBLE PRECISION,
        wind_gust_ms DOUBLE PRECISION, wind_dir_deg DOUBLE PRECISION, pressure_hpa DOUBLE PRECISION,
        sea_level_pressure_hpa DOUBLE PRECISION, visibility_m DOUBLE PRECISION,
        precip_last_hour_mm DOUBLE PRECISION, description TEXT, qc TEXT NOT NULL,
        fetched_at TIMESTAMPTZ NOT NULL, revision INTEGER NOT NULL,
        PRIMARY KEY (source, station, observed_at))""",
    "CREATE INDEX ASYNC IF NOT EXISTS ix_obs_station_time ON observations (station, observed_at)",
    """CREATE TABLE IF NOT EXISTS ingestion_runs (
        id UUID PRIMARY KEY, provider VARCHAR(32) NOT NULL, started_at TIMESTAMPTZ NOT NULL,
        finished_at TIMESTAMPTZ, rows_inserted INTEGER NOT NULL, rows_updated INTEGER NOT NULL,
        status VARCHAR(16) NOT NULL, error TEXT)""",
    FORECAST_DDL,
]
UPSERT = sa.text(
    """INSERT INTO observations (source, station, observed_at, temperature_c, dewpoint_c,
        humidity_pct, wind_speed_ms, wind_gust_ms, wind_dir_deg, pressure_hpa,
        sea_level_pressure_hpa, visibility_m, precip_last_hour_mm, description, qc, fetched_at,
        revision)
    VALUES (:source, :station, :observed_at, :temperature_c, :dewpoint_c, :humidity_pct,
        :wind_speed_ms, :wind_gust_ms, :wind_dir_deg, :pressure_hpa, :sea_level_pressure_hpa,
        :visibility_m, :precip_last_hour_mm, :description, :qc, :fetched_at, 1)
    ON CONFLICT (source, station, observed_at) DO UPDATE SET fetched_at = excluded.fetched_at"""
)


def engine_for(host: str):  # type: ignore[no-untyped-def]
    dsql = boto3.client("dsql", region_name=REGION)
    engine = create_async_engine(f"postgresql+asyncpg://admin@{host}:5432/postgres?ssl=require")

    @event.listens_for(engine.sync_engine, "do_connect")
    def _token(dialect, conn_rec, cargs, cparams):  # type: ignore[no-untyped-def]
        cparams["password"] = dsql.generate_db_connect_admin_auth_token(host, REGION)

    return engine


def obs_params(records):  # type: ignore[no-untyped-def]
    out = []
    for r in records:
        values = {k: getattr(r.values, k) for k in r.values.__dataclass_fields__ if k != "qc"}
        out.append({"source": r.key.source, "station": r.key.station,
                    "observed_at": r.key.observed_at, **values,
                    "qc": json.dumps(dict(r.values.qc)), "fetched_at": r.fetched_at})
    return out


async def main(host: str, days: int) -> dict[str, object]:
    engine = engine_for(host)
    for ddl in DDL:  # DSQL: one DDL statement per transaction
        async with engine.begin() as conn:
            await conn.execute(sa.text(ddl))
    rng = random.Random(7)
    forecast = sa.table("spike_forecast_periods", *(sa.column(c) for c in forecast_rows(START, rng)[0]))
    timings = []
    for i in range(days * 24):
        hour = START + timedelta(hours=i)
        began = time.perf_counter()
        async with engine.begin() as conn:
            await conn.execute(UPSERT, obs_params(hourly_batch(hour, rng)))
            await conn.execute(sa.text(
                "INSERT INTO ingestion_runs VALUES (:id, 'nws', now(), now(), 18, 0, 'ok', NULL)"),
                {"id": uuid.uuid4()})
        async with engine.begin() as conn:
            await conn.execute(sa.insert(forecast), forecast_rows(hour, rng))
            await conn.execute(sa.text(
                "DELETE FROM spike_forecast_periods WHERE issued_at < :cutoff "
                "AND extract(hour from issued_at AT TIME ZONE 'UTC')::int % 6 <> 0"),
                {"cutoff": hour - timedelta(hours=48)})
        timings.append((time.perf_counter() - began) * 1000)

    async def history() -> float:
        began = time.perf_counter()
        async with engine.connect() as conn:
            rows = (await conn.execute(sa.text(HISTORY_SQL), {"station": "K0S9", "since": START})).all()
        assert rows
        return (time.perf_counter() - began) * 1000

    warm = [await history() for _ in range(50)]
    fresh = []
    for _ in range(8):
        await engine.dispose()  # new TLS + IAM-token connection each sample
        fresh.append(await history())
    async with engine.connect() as conn:
        counts = {t: int((await conn.execute(sa.text(f"SELECT count(*) FROM {t}"))).scalar_one())
                  for t in ("observations", "spike_forecast_periods", "ingestion_runs")}
    await engine.dispose()
    return {"days_simulated": days, "batches": days * 24, "batch_write": summary(timings),
            "history_warm": summary(warm), "history_fresh_connection": summary(fresh),
            "row_counts": counts, "finished_at": datetime.now(UTC).isoformat(),
            "client": "laptop (Whidbey Island) -> us-east-1"}


if __name__ == "__main__":
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    result = asyncio.run(main(sys.argv[1], days))
    (HERE / "dsql_results.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
