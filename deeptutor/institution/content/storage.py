"""``ObjectStore`` for institutional objects (C4, IP-D39).

The pilot uses S3 in ap-south-1 with SSE-KMS and versioning; the filesystem
store serves tests and localhost development. Every key starts with
``<tenant_id>/`` and is content-addressed (``<tenant_id>/objects/<sha256>``).
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
from typing import Protocol


class ObjectStoreError(RuntimeError):
    pass


@dataclass(frozen=True)
class ObjectInfo:
    key: str
    sha256: str
    byte_size: int
    media_type: str


def object_key(tenant_id: str, data: bytes) -> str:
    return f"{tenant_id}/objects/{hashlib.sha256(data).hexdigest()}"


def check_key(tenant_id: str, key: str) -> None:
    if not key.startswith(f"{tenant_id}/") or ".." in key or "\\" in key:
        raise ObjectStoreError("object key outside the tenant prefix")


class ObjectStore(Protocol):
    def put(self, tenant_id: str, data: bytes, media_type: str) -> ObjectInfo: ...

    def get(self, tenant_id: str, key: str) -> bytes: ...

    def head(self, tenant_id: str, key: str) -> ObjectInfo | None: ...


class FilesystemObjectStore:
    """Tests and localhost only (an encrypted volume in any real use)."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def _path(self, tenant_id: str, key: str) -> Path:
        check_key(tenant_id, key)
        return self.root / key

    def put(self, tenant_id: str, data: bytes, media_type: str) -> ObjectInfo:
        key = object_key(tenant_id, data)
        path = self._path(tenant_id, key)
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(data)
            path.with_suffix(".type").write_text(media_type, encoding="utf-8")
        return ObjectInfo(key, key.rsplit("/", 1)[1], len(data), media_type)

    def get(self, tenant_id: str, key: str) -> bytes:
        path = self._path(tenant_id, key)
        if not path.is_file():
            raise ObjectStoreError("object not found")
        return path.read_bytes()

    def head(self, tenant_id: str, key: str) -> ObjectInfo | None:
        path = self._path(tenant_id, key)
        if not path.is_file():
            return None
        media = path.with_suffix(".type")
        return ObjectInfo(key, key.rsplit("/", 1)[1], path.stat().st_size,
                          media.read_text(encoding="utf-8") if media.exists() else "application/octet-stream")


class S3ObjectStore:
    def __init__(self, bucket: str, *, kms_key_id: str, region: str = "ap-south-1", client=None) -> None:
        if region != "ap-south-1":
            raise ObjectStoreError("institutional objects stay in ap-south-1 (IP-D39)")
        if client is None:
            import boto3

            client = boto3.client("s3", region_name=region)
        self.client, self.bucket, self.kms_key_id = client, bucket, kms_key_id

    def put(self, tenant_id: str, data: bytes, media_type: str) -> ObjectInfo:
        key = object_key(tenant_id, data)
        digest = key.rsplit("/", 1)[1]
        self.client.put_object(
            Bucket=self.bucket, Key=key, Body=data, ContentType=media_type,
            ServerSideEncryption="aws:kms", SSEKMSKeyId=self.kms_key_id,
            Metadata={"sha256": digest},
        )
        return ObjectInfo(key, digest, len(data), media_type)

    def get(self, tenant_id: str, key: str) -> bytes:
        check_key(tenant_id, key)
        try:
            return self.client.get_object(Bucket=self.bucket, Key=key)["Body"].read()
        except self.client.exceptions.NoSuchKey as exc:
            raise ObjectStoreError("object not found") from exc

    def head(self, tenant_id: str, key: str) -> ObjectInfo | None:
        check_key(tenant_id, key)
        from botocore.exceptions import ClientError

        try:
            meta = self.client.head_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in {"404", "NoSuchKey", "NotFound"}:
                return None
            raise
        return ObjectInfo(key, meta.get("Metadata", {}).get("sha256", ""), meta["ContentLength"],
                          meta.get("ContentType", "application/octet-stream"))
