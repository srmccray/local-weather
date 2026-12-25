"""Outbound-network policy shared by every provider adapter (ADR-0020).

In ``fixtures`` mode (``dev.py up --offline`` and tests) no adapter may reach a
non-loopback host. Provider HTTP clients call :func:`assert_outbound_allowed`
before every request; TASK-0009 wires it into the shared client factory.
"""

from __future__ import annotations

from ipaddress import ip_address
from urllib.parse import urlsplit

LOOPBACK_NAMES = frozenset({"localhost"})


class OutboundBlockedError(RuntimeError):
    """Raised when a request would leave the machine in fixtures mode."""


def is_loopback(url: str) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    if host in LOOPBACK_NAMES:
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def assert_outbound_allowed(provider_mode: str, url: str) -> None:
    if provider_mode == "fixtures" and not is_loopback(url):
        raise OutboundBlockedError(f"outbound request blocked in fixtures mode: {url}")
