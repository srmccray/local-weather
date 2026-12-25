"""Manage the lw_site signing keys in SSM and the CloudFront KeyValueStore (ADR-0026).

SSM ``<prefix>/SITE_SESSION_KEYS`` is the source of truth; the KVS holds the same kids for
the edge gate. Order matters: a new kid reaches the KVS before SSM makes it active, and a
retired kid leaves SSM before the KVS. Only kids are printed, never secrets.

Usage (owner's AWS profile):
  uv run python scripts/rotate_site_key.py init
  uv run python scripts/rotate_site_key.py sync      # after the first gated deploy
  uv run python scripts/rotate_site_key.py rotate
  uv run python scripts/rotate_site_key.py retire --older-than 13h
  uv run python scripts/rotate_site_key.py revoke-all  # kill switch: ends every session
  uv run python scripts/rotate_site_key.py status
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Protocol

from composition.site_session import SiteKeyRing

DEFAULT_PREFIX = "/local-weather/prod"
DEFAULT_STACK = "LocalWeatherStack"
KVS_OUTPUT = "SiteKeyValueStoreArn"
DURATION = re.compile(r"^(\d+)([smhd])$")
COMMANDS = ["init", "sync", "rotate", "retire", "revoke-all", "status"]
UNITS = {"s": "seconds", "m": "minutes", "h": "hours", "d": "days"}


class RingStore(Protocol):
    def read(self) -> SiteKeyRing | None: ...
    def write(self, ring: SiteKeyRing) -> None: ...


class EdgeKeys(Protocol):
    def kids(self) -> set[str]: ...
    def put(self, kid: str, secret: str) -> None: ...
    def delete(self, kid: str) -> None: ...


def parse_duration(text: str) -> timedelta:
    match = DURATION.match(text.strip())
    if not match:
        raise argparse.ArgumentTypeError(f"duration like 13h or 30m, got {text!r}")
    return timedelta(**{UNITS[match.group(2)]: int(match.group(1))})


def push(ring: SiteKeyRing, edge: EdgeKeys, kids: Sequence[str]) -> None:
    for kid in kids:
        edge.put(kid, ring.keys[kid])


def prune(ring: SiteKeyRing, edge: EdgeKeys) -> list[str]:
    stale = sorted(edge.kids() - set(ring.keys))
    for kid in stale:
        edge.delete(kid)
    return stale


def run(
    command: str,
    store: RingStore,
    edge: Callable[[], EdgeKeys],
    now: datetime,
    older_than: timedelta,
    out: Callable[[str], None] = print,
) -> int:
    ring = store.read()
    if command == "init":
        if ring is not None:
            out(f"SITE_SESSION_KEYS already exists (active {ring.active}); refusing to overwrite")
            return 1
        ring = SiteKeyRing.generate(now)
        store.write(ring)
        out(f"created SITE_SESSION_KEYS with active kid {ring.active}")
        return 0
    if ring is None:
        out("SITE_SESSION_KEYS is missing; run init first")
        return 1
    if command == "status":
        edge_kids = sorted(edge().kids())
        out(f"active {ring.active}; ssm kids {sorted(ring.keys)}; edge kids {edge_kids}")
        return 0
    keys = edge()
    if command == "sync":
        push(ring, keys, sorted(ring.keys))
        out(f"edge now holds {sorted(ring.keys)}; removed {prune(ring, keys)}")
        return 0
    if command in {"rotate", "revoke-all"}:
        ring = ring.rotated(now)
        push(ring, keys, [ring.active])
        store.write(ring)
        out(f"active kid is now {ring.active}")
        if command == "rotate":
            return 0
        older_than = timedelta(0)
    retired = ring.retired(now, older_than)
    store.write(retired)
    out(f"retired {sorted(set(ring.keys) - set(retired.keys))}; removed {prune(retired, keys)}")
    return 0


class SsmRingStore:
    def __init__(self, client: Any, prefix: str) -> None:
        self.client, self.name = client, f"{prefix.rstrip('/')}/SITE_SESSION_KEYS"

    def read(self) -> SiteKeyRing | None:
        try:
            response = self.client.get_parameter(Name=self.name, WithDecryption=True)
        except self.client.exceptions.ParameterNotFound:
            return None
        return SiteKeyRing.parse(str(response["Parameter"]["Value"]))

    def write(self, ring: SiteKeyRing) -> None:
        self.client.put_parameter(
            Name=self.name, Value=ring.dump(), Type="SecureString", Overwrite=True
        )


class CliEdgeKeys:
    """``aws cloudfront-keyvaluestore`` (the CLI bundles the SigV4A signer boto3 lacks)."""

    def __init__(self, arn: str) -> None:
        self.arn = arn

    def call(self, *args: str, body: dict[str, str] | None = None) -> dict[str, Any]:
        command = ["aws", "cloudfront-keyvaluestore", *args, "--kvs-arn", self.arn]
        with tempfile.TemporaryDirectory() as tmp:
            if body is not None:  # secrets go through a 0600 file, never argv
                path = Path(tmp) / "input.json"
                path.touch(mode=0o600)
                path.write_text(json.dumps(body), encoding="utf-8")
                command += ["--cli-input-json", f"file://{path}"]
            done = subprocess.run(command, capture_output=True, text=True, check=False)
        if done.returncode != 0:
            raise SystemExit(f"aws cloudfront-keyvaluestore {args[0]} failed: {done.stderr[-300:]}")
        return json.loads(done.stdout or "{}")

    def etag(self) -> str:
        return str(self.call("describe-key-value-store")["ETag"])

    def kids(self) -> set[str]:
        items = self.call("list-keys").get("Items", [])
        return {str(item["Key"]) for item in items}

    def put(self, kid: str, secret: str) -> None:
        self.call("put-key", body={"Key": kid, "Value": secret, "IfMatch": self.etag()})

    def delete(self, kid: str) -> None:
        self.call("delete-key", body={"Key": kid, "IfMatch": self.etag()})


def stack_output(cfn: Any, stack: str, key: str) -> str:
    outputs = cfn.describe_stacks(StackName=stack)["Stacks"][0].get("Outputs", [])
    for output in outputs:
        if output["OutputKey"] == key:
            return str(output["OutputValue"])
    raise SystemExit(f"{stack} has no {key} output; deploy the gated stack first")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--prefix", default=DEFAULT_PREFIX)
    parser.add_argument("--stack", default=DEFAULT_STACK)
    parser.add_argument("--kvs-arn", default="", help=f"default: the stack's {KVS_OUTPUT} output")
    parser.add_argument("--older-than", type=parse_duration, default=timedelta(hours=13))
    parser.add_argument("--region", default="us-east-1")
    args = parser.parse_args(argv)

    import boto3

    store = SsmRingStore(boto3.client("ssm", region_name=args.region), args.prefix)

    def edge() -> EdgeKeys:
        cfn = boto3.client("cloudformation", region_name=args.region)
        return CliEdgeKeys(args.kvs_arn or stack_output(cfn, args.stack, KVS_OUTPUT))

    return run(args.command, store, edge, datetime.now(UTC), args.older_than)


if __name__ == "__main__":
    sys.exit(main())
