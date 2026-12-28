"""CloudWatch Embedded Metric Format for collector runs (TASK-0044).

The job prints one EMF document per run. CloudWatch turns it into metrics with no
API call and no extra cost beyond the log line, and the stack alarms on them:
no successful run for 3 h, the newest observation older than 3 h, or history days
overdue for a day (TASK-0051).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

NAMESPACE = "LocalWeather"
RUN_OK = "CollectorRunOk"
ROWS = "RowsWritten"
OBSERVATION_AGE = "NewestObservationAgeSeconds"
HISTORY_OVERDUE = "HistoryOverdueDays"


def emf_document(
    *,
    function_name: str,
    ok: bool,
    rows_written: int,
    newest_observed_at: datetime | None,
    now: datetime,
    history_overdue_days: int | None = None,
) -> dict[str, Any]:
    """One EMF document. The age metric is omitted until any observation exists, and the
    history metric (TASK-0051) when the run published nothing."""
    if now.tzinfo is None or (newest_observed_at is not None and newest_observed_at.tzinfo is None):
        raise ValueError("metric times must be timezone-aware")
    metrics: list[dict[str, str]] = [
        {"Name": RUN_OK, "Unit": "Count"},
        {"Name": ROWS, "Unit": "Count"},
    ]
    values: dict[str, Any] = {RUN_OK: 1 if ok else 0, ROWS: max(rows_written, 0)}
    if newest_observed_at is not None:
        metrics.append({"Name": OBSERVATION_AGE, "Unit": "Seconds"})
        values[OBSERVATION_AGE] = max((now - newest_observed_at).total_seconds(), 0.0)
    if history_overdue_days is not None:
        metrics.append({"Name": HISTORY_OVERDUE, "Unit": "Count"})
        values[HISTORY_OVERDUE] = max(history_overdue_days, 0)
    return {
        "_aws": {
            "Timestamp": int(now.timestamp() * 1000),
            "CloudWatchMetrics": [
                {"Namespace": NAMESPACE, "Dimensions": [["FunctionName"]], "Metrics": metrics}
            ],
        },
        "FunctionName": function_name,
        **values,
    }
