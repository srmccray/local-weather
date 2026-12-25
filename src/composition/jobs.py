"""Scheduled jobs invoked by EventBridge Scheduler with ``{"job": "<name>"}`` (TASK-0006).

``collect`` (TASK-0011) is the hourly collector. ``heartbeat`` lets an operator
exercise the scheduled path with ``aws lambda invoke`` without touching (or waking)
the database.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping
from typing import Any

from core.settings import Settings
from ingestion.collector import collect as run_collector

Job = Callable[[Settings, Mapping[str, Any]], Mapping[str, Any]]


class UnknownJobError(LookupError):
    """Raised so a mis-targeted schedule fails loudly (and lands in its DLQ)."""


def heartbeat(settings: Settings, _event: Mapping[str, Any]) -> Mapping[str, Any]:
    return {"job": "heartbeat", "status": "ok", "version": settings.app_version}


def collect(settings: Settings, _event: Mapping[str, Any]) -> Mapping[str, Any]:
    return asyncio.run(run_collector(settings)).as_dict()


JOBS: dict[str, Job] = {"heartbeat": heartbeat, "collect": collect}


def is_job_event(event: object) -> bool:
    return isinstance(event, Mapping) and "job" in event and "requestContext" not in event


def run_job(settings: Settings, event: Mapping[str, Any]) -> Mapping[str, Any]:
    name = str(event.get("job", ""))
    job = JOBS.get(name)
    if job is None:
        raise UnknownJobError(f"unknown job {name!r}; registered: {sorted(JOBS)}")
    return job(settings, event)
