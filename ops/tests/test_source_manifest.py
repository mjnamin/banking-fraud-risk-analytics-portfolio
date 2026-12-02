import json
from pathlib import Path

import pytest

from ops.source_manifest import ManifestError, load_manifest, verify_s3_objects

ROOT = Path(__file__).resolve().parents[2]


class FakeS3:
    def __init__(self, objects: dict[str, tuple[int, str]]) -> None:
        self.objects = objects
        self.calls: list[str] = []

    def head_object(self, *, Bucket: str, Key: str) -> dict:
        assert Bucket == "replace-with-your-private-bucket"
        self.calls.append(Key)
        if Key not in self.objects:
            raise FileNotFoundError(Key)
        size, etag = self.objects[Key]
        return {"ContentLength": size, "ETag": f'"{etag}"'}


def actual_manifest_dict() -> dict:
    return json.loads((ROOT / "data/source_manifest.json").read_text(encoding="utf-8"))


def test_loads_only_two_uploaded_historical_objects(tmp_path: Path) -> None:
    source = actual_manifest_dict()
    path = tmp_path / "source.json"
    path.write_text(json.dumps(source), encoding="utf-8")
    manifest = load_manifest(path)
    assert len(manifest.objects) == 2
    assert {item.role for item in manifest.objects} == {
        "historical_transactions",
        "historical_users",
    }
    assert all(item.key.startswith(source["s3_prefix"]) for item in manifest.objects)


@pytest.mark.parametrize(
    ("change", "field"),
    [
        (lambda value: value.pop("s3_bucket"), "s3_bucket"),
        (lambda value: value["files"][0].update(s3_key=""), "s3_key"),
        (lambda value: value["files"][0].update(size_bytes=0), "size_bytes"),
        (
            lambda value: value["files"][1].update(s3_key=value["files"][0]["s3_key"]),
            "s3_key",
        ),
        (
            lambda value: value["files"][1].update(role="simulated_incremental_only"),
            "historical_users",
        ),
    ],
)
def test_rejects_malformed_manifest(tmp_path: Path, change, field: str) -> None:
    source = actual_manifest_dict()
    change(source)
    path = tmp_path / "source.json"
    path.write_text(json.dumps(source), encoding="utf-8")
    with pytest.raises(ManifestError, match=field):
        load_manifest(path)


def test_verifies_metadata_and_stable_batch_id() -> None:
    manifest = load_manifest(ROOT / "data/source_manifest.json")
    client = FakeS3(
        {item.key: (item.size_bytes, item.etag) for item in manifest.objects}
    )
    first = verify_s3_objects(manifest, client)
    second = verify_s3_objects(manifest, client)
    assert len(first.batch_id) == 64
    assert first.batch_id == second.batch_id
    assert len(client.calls) == 4


def test_missing_object_fails_before_build() -> None:
    manifest = load_manifest(ROOT / "data/source_manifest.json")
    client = FakeS3({})
    with pytest.raises(ManifestError, match="missing"):
        verify_s3_objects(manifest, client)


def test_changed_etag_fails() -> None:
    manifest = load_manifest(ROOT / "data/source_manifest.json")
    client = FakeS3(
        {item.key: (item.size_bytes, "0" * 32) for item in manifest.objects}
    )
    with pytest.raises(ManifestError, match="ETag"):
        verify_s3_objects(manifest, client)

