"""Runtime configuration for the deployed app (movie-ranking-v2 pattern, ADR-0021).

Production sets only ``SSM_PARAMETER_PREFIX`` (for example ``/local-weather/prod``).
Every SecureString under it becomes the setting of the same name. The boto3 client
is built here so ``core`` stays free of AWS clients.
"""

from __future__ import annotations

import os
from functools import lru_cache

from core.settings import Settings
from core.ssm import load_ssm_parameters


def build_settings(ssm_client: object = None, **overrides: object) -> Settings:
    """Settings with every SSM parameter under SSM_PARAMETER_PREFIX overlaid (prod).

    Explicit ``overrides`` win over SSM, which wins over the environment and ``.env``.
    """
    prefix = str(
        overrides.get("ssm_parameter_prefix") or os.environ.get("SSM_PARAMETER_PREFIX", "")
    )
    region = str(overrides.get("aws_region") or os.environ.get("AWS_REGION") or "us-east-1")
    merged: dict[str, object] = {}
    if prefix.strip():
        if ssm_client is None:
            import boto3

            ssm_client = boto3.client("ssm", region_name=region)
        loaded = load_ssm_parameters(prefix, ssm_client)
        merged = {name.lower(): value for name, value in loaded.items()}
        merged["ssm_parameter_prefix"] = prefix
        merged["aws_region"] = region
    merged.update(overrides)
    return Settings(**merged)  # type: ignore[arg-type]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return build_settings()
