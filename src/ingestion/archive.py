"""Raw payload archive (ADR-0023): one gzip JSON batch per provider per run.

``archive_from_url`` picks the adapter: ``file://<path>`` for dev/tests and
``s3://<bucket>/<prefix>`` in production (bucket and Glacier IR lifecycle: TASK-0043).
"""

from __future__ import annotations

import asyncio
import gzip
import json
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import httpx

from ingestion.archive_keys import archive_key

FORMAT_VERSION = 1


@dataclass(frozen=True)
class ArchivedFetch:
    url: str
    fetched_at: datetime
    status: int
    payload: Any


@dataclass(frozen=True)
class ArchiveBatch:
    provider: str
    run_started: datetime
    fetches: tuple[ArchivedFetch, ...]


def encode(batch: ArchiveBatch) -> bytes:
    doc = {
        "format": FORMAT_VERSION,
        "provider": batch.provider,
        "run_started": batch.run_started.isoformat(),
        "fetches": [
            {
                "url": f.url,
                "fetched_at": f.fetched_at.isoformat(),
                "status": f.status,
                "payload": f.payload,
            }
            for f in batch.fetches
        ],
    }
    return gzip.compress(json.dumps(doc, sort_keys=True).encode(), mtime=0)


def decode(data: bytes) -> ArchiveBatch:
    doc = json.loads(gzip.decompress(data))
    return ArchiveBatch(
        provider=doc["provider"],
        run_started=datetime.fromisoformat(doc["run_started"]),
        fetches=tuple(
            ArchivedFetch(
                f["url"], datetime.fromisoformat(f["fetched_at"]), f["status"], f["payload"]
            )
            for f in doc["fetches"]
        ),
    )


class PayloadArchive(Protocol):
    async def put(self, key: str, data: bytes) -> None: ...

    async def get(self, key: str) -> bytes: ...

    async def list(self, prefix: str) -> list[str]: ...


class FileArchive:
    def __init__(self, root: Path) -> None:
        self.root = root

    async def put(self, key: str, data: bytes) -> None:
        path = self.root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    async def get(self, key: str) -> bytes:
        return (self.root / key).read_bytes()

    async def list(self, prefix: str) -> list[str]:
        base = self.root / prefix
        if not base.is_dir():
            return []
        return sorted(p.relative_to(self.root).as_posix() for p in base.rglob("*") if p.is_file())


class S3Archive:
    def __init__(self, client: Any, bucket: str, prefix: str = "") -> None:
        self.client, self.bucket, self.prefix = client, bucket, prefix.strip("/")

    def _full(self, key: str) -> str:
        return f"{self.prefix}/{key}" if self.prefix else key

    async def put(self, key: str, data: bytes) -> None:
        await asyncio.to_thread(
            self.client.put_object,
            Bucket=self.bucket,
            Key=self._full(key),
            Body=data,
            ContentType="application/json",
            ContentEncoding="gzip",
        )

    async def get(self, key: str) -> bytes:
        response = await asyncio.to_thread(
            self.client.get_object, Bucket=self.bucket, Key=self._full(key)
        )
        return bytes(response["Body"].read())

    async def list(self, prefix: str) -> list[str]:
        keys: list[str] = []
        token: dict[str, str] = {}
        while True:
            page = await asyncio.to_thread(
                self.client.list_objects_v2, Bucket=self.bucket, Prefix=self._full(prefix), **token
            )
            strip = len(self.prefix) + 1 if self.prefix else 0
            keys += [item["Key"][strip:] for item in page.get("Contents", [])]
            if not page.get("IsTruncated"):
                return sorted(keys)
            token = {"ContinuationToken": page["NextContinuationToken"]}


def archive_from_url(url: str, s3_client: Any = None) -> PayloadArchive:
    if url.startswith("file://"):
        return FileArchive(Path(url.removeprefix("file://")))
    if url.startswith("s3://"):
        bucket, _, prefix = url.removeprefix("s3://").partition("/")
        if not bucket:
            raise ValueError("s3 archive URL needs a bucket: s3://<bucket>/<prefix>")
        if s3_client is None:
            import boto3

            s3_client = boto3.client("s3")
        return S3Archive(s3_client, bucket, prefix)
    raise ValueError(f"ARCHIVE_URL must be file:// or s3://, got {url!r}")


SECRET_PARAMS = frozenset({"api_key", "apikey", "key", "token"})


def redact_url(url: httpx.URL) -> str:
    """The URL with secret query values (AirNow's ``API_KEY``) replaced (TASK-0015)."""
    params = [
        (k, "<redacted>" if k.lower() in SECRET_PARAMS else v) for k, v in url.params.multi_items()
    ]
    return str(url.copy_with(params=params)) if params else str(url)


@dataclass
class ArchiveRecorder:
    """Collects every 200 JSON response of an httpx client during one run."""

    clock: Callable[[], datetime] = lambda: datetime.now(UTC)
    fetches: list[ArchivedFetch] = field(default_factory=list)

    async def on_response(self, response: httpx.Response) -> None:
        if response.status_code != 200:
            return
        await response.aread()
        self.fetches.append(
            ArchivedFetch(redact_url(response.request.url), self.clock(), 200, response.json())
        )

    async def flush(self, archive: PayloadArchive, provider: str, started: datetime) -> str | None:
        if not self.fetches:
            return None
        key = archive_key(provider, started)
        await archive.put(key, encode(ArchiveBatch(provider, started, tuple(self.fetches))))
        self.fetches.clear()
        return key


class HasClient(Protocol):
    client: httpx.AsyncClient


@asynccontextmanager
async def archiving[A: HasClient](
    adapter: A,
    archive: PayloadArchive,
    provider: str,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> AsyncIterator[A]:
    """Archive every payload ``adapter`` fetches inside the block as one batch object."""
    recorder = ArchiveRecorder(clock)
    started = clock()
    hooks = adapter.client.event_hooks
    hooks["response"] = [*hooks.get("response", []), recorder.on_response]
    try:
        yield adapter
    finally:
        hooks["response"] = [h for h in hooks["response"] if h != recorder.on_response]
        await recorder.flush(archive, provider, started)
