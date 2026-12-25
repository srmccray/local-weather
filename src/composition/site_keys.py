"""Where the BFF gets the site-cookie key ring (ADR-0026, TASK-0038).

Settings are cached for a container's life, so in prod the ring is re-read from SSM at
most every ``RELOAD_SECONDS``. Otherwise a warm Lambda would keep minting with a kid that
``rotate_site_key.py retire`` already removed from the edge, and the owner would bounce
between the gate and ``/resume``. Local and test runs use an ephemeral per-process ring.
"""

from __future__ import annotations

import contextlib
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from composition.site_session import SiteKeyRing
from core.settings import Settings

RELOAD_SECONDS = 300.0
PARAMETER_NAME = "SITE_SESSION_KEYS"

KeyRingSource = Callable[[], SiteKeyRing]


class ReloadingKeyRing:
    """Return the cached ring, re-reading ``load`` after ``ttl`` seconds; keep the last good."""

    def __init__(
        self,
        initial: SiteKeyRing,
        load: Callable[[], str],
        clock: Callable[[], float] = time.monotonic,
        ttl: float = RELOAD_SECONDS,
    ) -> None:
        self._ring, self._load, self._clock, self._ttl = initial, load, clock, ttl
        self._loaded_at = clock()

    def __call__(self) -> SiteKeyRing:
        now = self._clock()
        if now - self._loaded_at >= self._ttl:
            self._loaded_at = now
            # An SSM blip or a bad edit must not end every session: keep the last good ring.
            with contextlib.suppress(Exception):
                self._ring = SiteKeyRing.parse(self._load())
        return self._ring


def ssm_loader(client: Any, prefix: str) -> Callable[[], str]:
    name = f"{prefix.rstrip('/')}/{PARAMETER_NAME}"

    def load() -> str:
        response = client.get_parameter(Name=name, WithDecryption=True)
        return str(response["Parameter"]["Value"])

    return load


def key_ring_source(settings: Settings, ssm_client: Any = None) -> KeyRingSource:
    """Static ring from settings, reloading from SSM when a prefix is configured."""
    if not settings.site_session_keys.strip():
        ephemeral = SiteKeyRing.generate(datetime.now(UTC))
        return lambda: ephemeral
    initial = SiteKeyRing.parse(settings.site_session_keys)
    prefix = settings.ssm_parameter_prefix.strip()
    if not prefix:
        return lambda: initial
    if ssm_client is None:
        import boto3

        ssm_client = boto3.client("ssm", region_name=settings.aws_region)
    return ReloadingKeyRing(initial, ssm_loader(ssm_client, prefix))
