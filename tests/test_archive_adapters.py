"""PayloadArchive adapters and the recorder through their public entry points."""

from __future__ import annotations

import asyncio
import io
from datetime import UTC, datetime
from pathlib import Path

import boto3
import pytest
from botocore.response import StreamingBody
from botocore.stub import Stubber

from ingestion.archive import (
    ArchiveBatch,
    ArchivedFetch,
    FileArchive,
    S3Archive,
    archive_from_url,
    decode,
    encode,
)

AT = datetime(2026, 12, 24, 23, 15, tzinfo=UTC)
BATCH = ArchiveBatch("nws", AT, (ArchivedFetch("https://x/y", AT, 200, {"a": [1, None]}),))


def test_encode_is_deterministic_gzip_that_round_trips() -> None:
    data = encode(BATCH)
    assert data[:2] == b"\x1f\x8b"
    assert encode(BATCH) == data
    assert decode(data) == BATCH


def test_file_archive_put_get_list(tmp_path: Path) -> None:
    archive = FileArchive(tmp_path)

    async def go() -> None:
        await archive.put("raw/nws/2026/12/24/b.json.gz", b"2")
        await archive.put("raw/nws/2026/12/24/a.json.gz", b"1")
        assert await archive.list("raw/nws/2026/12/24/") == [
            "raw/nws/2026/12/24/a.json.gz",
            "raw/nws/2026/12/24/b.json.gz",
        ]
        assert await archive.get("raw/nws/2026/12/24/a.json.gz") == b"1"
        assert await archive.list("raw/nws/2026/12/25/") == []

    asyncio.run(go())


def test_archive_url_selection(tmp_path: Path) -> None:
    local = archive_from_url(f"file://{tmp_path}")
    assert isinstance(local, FileArchive) and local.root == tmp_path
    s3 = archive_from_url("s3://bucket/some/prefix/", s3_client=object())
    assert isinstance(s3, S3Archive) and (s3.bucket, s3.prefix) == ("bucket", "some/prefix")
    with pytest.raises(ValueError, match="needs a bucket"):
        archive_from_url("s3:///nope")
    with pytest.raises(ValueError, match="file:// or s3://"):
        archive_from_url("https://example.com")


def test_s3_archive_against_a_stubbed_client() -> None:
    client = boto3.client(
        "s3", region_name="us-west-2", aws_access_key_id="x", aws_secret_access_key="x"
    )
    archive = S3Archive(client, "bucket", "archive")
    key = "raw/nws/2026/12/24/a.json.gz"
    with Stubber(client) as stub:
        stub.add_response(
            "put_object",
            {},
            {
                "Bucket": "bucket",
                "Key": f"archive/{key}",
                "Body": b"data",
                "ContentType": "application/json",
                "ContentEncoding": "gzip",
            },
        )
        stub.add_response(
            "get_object",
            {"Body": StreamingBody(io.BytesIO(b"data"), 4)},
            {"Bucket": "bucket", "Key": f"archive/{key}"},
        )
        stub.add_response(
            "list_objects_v2",
            {
                "Contents": [{"Key": f"archive/{key}"}],
                "IsTruncated": True,
                "NextContinuationToken": "t",
            },
            {"Bucket": "bucket", "Prefix": "archive/raw/nws/"},
        )
        stub.add_response(
            "list_objects_v2",
            {"Contents": [{"Key": "archive/raw/nws/2026/12/23/z.json.gz"}], "IsTruncated": False},
            {"Bucket": "bucket", "Prefix": "archive/raw/nws/", "ContinuationToken": "t"},
        )

        async def go() -> None:
            await archive.put(key, b"data")
            assert await archive.get(key) == b"data"
            assert await archive.list("raw/nws/") == ["raw/nws/2026/12/23/z.json.gz", key]

        asyncio.run(go())
        stub.assert_no_pending_responses()
