from __future__ import annotations

from datetime import datetime
from pathlib import Path

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError, EndpointConnectionError

from .models import BucketItem, ObjectDetails, ObjectItem, Profile


class S3ExplorerError(RuntimeError):
    """Domain error for S3 explorer operations."""


class S3ClientAdapter:
    def __init__(self, profile: Profile):
        self.profile = profile
        self.client = boto3.client(
            "s3",
            endpoint_url=profile.url,
            region_name=profile.region,
            aws_access_key_id=profile.access_key,
            aws_secret_access_key=profile.secret_key,
            verify=profile.verify_tls,
            config=Config(
                s3={"addressing_style": profile.addressing_style or "path"},
                retries={"max_attempts": 1, "mode": "standard"},
            ),
        )

    def list_buckets(self) -> list[BucketItem]:
        try:
            payload = self.client.list_buckets()
        except EndpointConnectionError as exc:
            raise S3ExplorerError("Could not reach S3 endpoint.") from exc
        except ClientError as exc:
            raise _map_client_error("list buckets", exc) from exc

        buckets = []
        for bucket in payload.get("Buckets", []):
            buckets.append(BucketItem(name=bucket["Name"], created_at=bucket.get("CreationDate")))
        return buckets

    def list_objects(
        self,
        bucket: str,
        prefix: str = "",
        continuation: str | None = None,
        max_keys: int = 100,
    ) -> tuple[list[ObjectItem], str | None]:
        request: dict[str, object] = {"Bucket": bucket, "Prefix": prefix, "MaxKeys": max_keys}
        if continuation:
            request["ContinuationToken"] = continuation

        try:
            payload = self.client.list_objects_v2(**request)
        except ClientError as exc:
            raise _map_client_error(f"list objects in bucket '{bucket}'", exc) from exc

        objects: list[ObjectItem] = []
        for item in payload.get("Contents", []):
            objects.append(
                ObjectItem(
                    key=item["Key"],
                    size=item.get("Size", 0),
                    last_modified=item.get("LastModified"),
                    etag=item.get("ETag"),
                    storage_class=item.get("StorageClass"),
                )
            )

        next_token = payload.get("NextContinuationToken")
        return objects, next_token

    def head_object(self, bucket: str, key: str) -> ObjectDetails:
        try:
            payload = self.client.head_object(Bucket=bucket, Key=key)
        except ClientError as exc:
            raise _map_client_error(f"read metadata for '{bucket}/{key}'", exc) from exc

        return ObjectDetails(
            bucket=bucket,
            key=key,
            size=int(payload.get("ContentLength", 0)),
            content_type=payload.get("ContentType"),
            etag=payload.get("ETag"),
            last_modified=payload.get("LastModified"),
            storage_class=payload.get("StorageClass"),
            metadata={str(k): str(v) for k, v in payload.get("Metadata", {}).items()},
        )

    def get_text_preview(self, bucket: str, key: str, max_bytes: int = 65536) -> str | bytes:
        byte_end = max_bytes - 1
        try:
            payload = self.client.get_object(Bucket=bucket, Key=key, Range=f"bytes=0-{byte_end}")
        except ClientError as exc:
            raise _map_client_error(f"preview '{bucket}/{key}'", exc) from exc

        body = payload["Body"].read(max_bytes)
        try:
            return body.decode("utf-8")
        except UnicodeDecodeError:
            return body

    def download_object(self, bucket: str, key: str, dest_path: str) -> None:
        destination = Path(dest_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.client.download_file(bucket, key, str(destination))
        except ClientError as exc:
            raise _map_client_error(f"download '{bucket}/{key}'", exc) from exc

    def upload_file(self, bucket: str, key: str, source_path: str) -> None:
        source = Path(source_path)
        if not source.exists() or not source.is_file():
            raise S3ExplorerError(f"Upload source file does not exist: {source_path}")

        try:
            self.client.upload_file(str(source), bucket, key)
        except ClientError as exc:
            raise _map_client_error(f"upload to '{bucket}/{key}'", exc) from exc

    def delete_object(self, bucket: str, key: str) -> None:
        try:
            self.client.delete_object(Bucket=bucket, Key=key)
        except ClientError as exc:
            raise _map_client_error(f"delete '{bucket}/{key}'", exc) from exc


def _map_client_error(action: str, exc: ClientError) -> S3ExplorerError:
    code = exc.response.get("Error", {}).get("Code", "Unknown")
    if code in {"AccessDenied", "InvalidAccessKeyId", "SignatureDoesNotMatch"}:
        return S3ExplorerError(f"Permission/auth error while trying to {action}: {code}")
    if code in {"NoSuchBucket", "NoSuchKey", "NotFound"}:
        return S3ExplorerError(f"Resource not found while trying to {action}: {code}")
    return S3ExplorerError(f"S3 error while trying to {action}: {code}")


def format_dt(value: datetime | None) -> str:
    return value.isoformat() if value else "-"
