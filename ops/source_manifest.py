"""Validate the recorded S3 source snapshot without downloading or uploading data."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

EXPECTED_ROLES = ("historical_transactions", "historical_users")


class ManifestError(ValueError):
    """The source manifest or an S3 object disagrees with the expected snapshot."""


@dataclass(frozen=True)
class SourceObject:
    role: str
    key: str
    size_bytes: int
    etag: str


@dataclass(frozen=True)
class SourceManifest:
    bucket: str
    region: str
    prefix: str
    objects: tuple[SourceObject, ...]


@dataclass(frozen=True)
class VerifiedSource:
    bucket: str
    region: str
    batch_id: str
    objects: tuple[SourceObject, ...]


def _required_text(record: dict[str, Any], field: str) -> str:
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ManifestError(f"{field} must be a nonempty string")
    return value.strip()


def load_manifest(path: Path) -> SourceManifest:
    """Read the Phase 2 provenance file and select the two uploaded sources."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"Cannot read source manifest: {exc}") from exc
    if not isinstance(data, dict) or data.get("manifest_version") != 1:
        raise ManifestError("manifest_version must be 1")
    bucket = _required_text(data, "s3_bucket")
    region = _required_text(data, "s3_region")
    prefix = _required_text(data, "s3_prefix")
    files = data.get("files")
    if not isinstance(files, list):
        raise ManifestError("files must be a list")

    selected: list[SourceObject] = []
    for role in EXPECTED_ROLES:
        matches = [
            item
            for item in files
            if isinstance(item, dict) and item.get("role") == role
        ]
        if len(matches) != 1:
            raise ManifestError(f"Expected exactly one {role} source")
        item = matches[0]
        key = _required_text(item, "s3_key")
        if not key.startswith(prefix) or key.endswith("/"):
            raise ManifestError(f"s3_key for {role} must be a file under {prefix}")
        size = item.get("size_bytes")
        if type(size) is not int or size <= 0:
            raise ManifestError(f"size_bytes for {role} must be positive")
        etag = _required_text(item, "s3_etag").strip('"').lower()
        selected.append(SourceObject(role, key, size, etag))

    if len({item.key for item in selected}) != len(selected):
        raise ManifestError("s3_key values must be distinct")
    return SourceManifest(bucket, region, prefix, tuple(selected))


def verify_s3_objects(manifest: SourceManifest, s3_client: Any) -> VerifiedSource:
    """Use HeadObject only; reject changed bytes or ETags before dbt runs."""
    for item in manifest.objects:
        try:
            response = s3_client.head_object(Bucket=manifest.bucket, Key=item.key)
        except Exception as exc:
            raise ManifestError(
                f"S3 object missing or inaccessible: {item.key}"
            ) from exc
        if response.get("ContentLength") != item.size_bytes:
            raise ManifestError(f"size_bytes changed for {item.key}")
        observed_etag = str(response.get("ETag", "")).strip('"').lower()
        if observed_etag != item.etag:
            raise ManifestError(f"ETag changed for {item.key}")

    identity = {
        "bucket": manifest.bucket,
        "objects": [
            {
                "role": item.role,
                "key": item.key,
                "size_bytes": item.size_bytes,
                "etag": item.etag,
            }
            for item in sorted(manifest.objects, key=lambda value: value.role)
        ],
    }
    encoded = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )
    return VerifiedSource(
        manifest.bucket,
        manifest.region,
        hashlib.sha256(encoded).hexdigest(),
        manifest.objects,
    )
