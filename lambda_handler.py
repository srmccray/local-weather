"""AWS Lambda entrypoint: HTTP via Mangum, scheduled ``{"job": ...}`` events via jobs."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from mangum import Mangum

from composition.app import create_app
from composition.jobs import is_job_event, run_job
from composition.runtime_config import get_settings

settings = get_settings()
app = create_app(settings)
http_handler = Mangum(app, lifespan="off")


def handler(event: dict[str, Any], context: Any) -> Mapping[str, Any]:
    if is_job_event(event):
        return run_job(settings, event)
    return http_handler(event, context)
