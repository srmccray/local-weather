"""Pure SSM Parameter Store overlay logic (ADR-0021); the boto3 client is injected."""

from __future__ import annotations

from typing import Any


def short_name(prefix: str, name: str) -> str:
    """``/local-weather/prod/HOME_LAT`` under ``/local-weather/prod/`` -> ``HOME_LAT``."""
    return (name[len(prefix) :] if name.startswith(prefix) else name).upper()


def load_ssm_parameters(prefix: str, client: Any) -> dict[str, str]:
    """Every parameter directly under ``prefix``, decrypted, keyed by upper-case short name."""
    cleaned = prefix.strip()
    if not cleaned:
        return {}
    cleaned = cleaned if cleaned.endswith("/") else f"{cleaned}/"
    values: dict[str, str] = {}
    for page in client.get_paginator("get_parameters_by_path").paginate(
        Path=cleaned, Recursive=False, WithDecryption=True
    ):
        for param in page.get("Parameters", ()):
            if key := short_name(cleaned, str(param.get("Name", ""))):
                values[key] = str(param.get("Value", ""))
    return values
