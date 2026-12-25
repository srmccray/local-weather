"""Scheduled jobs invoked by EventBridge Scheduler with ``{"job": "<name>"}`` (TASK-0006).

The hourly ``collect`` schedule is deployed disabled; TASK-0011 registers ``collect``
here and enables it. ``heartbeat`` lets an operator exercise the scheduled path with
``aws lambda invoke`` without touching (or waking) the database.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from core.settings import Settings

Job = Callable[[Settings, Mapping[str, Any]], Mapping[str, Any]]


class UnknownJobError(LookupError):
    """Raised so a mis-targeted schedule fails loudly (and lands in its DLQ)."""


def heartbeat(settings: Settings, _event: Mapping[str, Any]) -> Mapping[str, Any]:
    return {"job": "heartbeat", "status": "ok", "version": settings.app_version}


JOBS: dict[str, Job] = {"heartbeat": heartbeat}


def is_job_event(event: object) -> bool:
    return isinstance(event, Mapping) and "job" in event and "requestContext" not in event


def run_job(settings: Settings, event: Mapping[str, Any]) -> Mapping[str, Any]:
    name = str(event.get("job", ""))
    job = JOBS.get(name)
    if job is None:
        raise UnknownJobError(f"unknown job {name!r}; registered: {sorted(JOBS)}")
    return job(settings, event)
