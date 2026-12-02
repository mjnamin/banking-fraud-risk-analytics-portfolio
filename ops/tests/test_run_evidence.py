import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from ops.pipeline import run_once
from ops.reconciliation import ReconciliationError, validate_summary
from ops.run_dbt import DbtRun
from ops.run_evidence import EvidenceError, RunEvidence, write_run_evidence
from ops.source_manifest import ManifestError


def passing_summary() -> dict:
    return {
        "SOURCE_FACT_RECONCILIATION_STATUS": "PASS",
        "SOURCE_TRANSACTION_COUNT": 24_386_900,
        "FACT_TRANSACTION_COUNT": 24_386_900,
        "TRANSACTION_COUNT_DIFFERENCE": 0,
        "SOURCE_TRANSACTION_AMOUNT": Decimal("123.45"),
        "FACT_TRANSACTION_AMOUNT": Decimal("123.45"),
        "TRANSACTION_AMOUNT_DIFFERENCE": Decimal("0.00"),
        "SOURCE_CONFIRMED_FRAUD_COUNT": 29_757,
        "FACT_CONFIRMED_FRAUD_COUNT": 29_757,
        "FRAUD_COUNT_DIFFERENCE": 0,
        "SOURCE_CONFIRMED_FRAUD_AMOUNT": Decimal("3231338.63"),
        "FACT_CONFIRMED_FRAUD_AMOUNT": Decimal("3231338.63"),
        "FRAUD_AMOUNT_DIFFERENCE": Decimal("0.00"),
    }


def test_reconciliation_accepts_exact_parity() -> None:
    result = validate_summary(passing_summary())
    assert result.source_rows == 24_386_900
    assert result.fact_rows == 24_386_900
    assert result.fraud_rows == 29_757


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("SOURCE_FACT_RECONCILIATION_STATUS", "FAIL"),
        ("TRANSACTION_COUNT_DIFFERENCE", 1),
        ("TRANSACTION_AMOUNT_DIFFERENCE", Decimal("0.01")),
        ("FRAUD_COUNT_DIFFERENCE", 1),
        ("FRAUD_AMOUNT_DIFFERENCE", Decimal("0.01")),
    ],
)
def test_reconciliation_rejects_mismatch(field: str, value) -> None:
    summary = passing_summary()
    summary[field] = value
    with pytest.raises(ReconciliationError, match=field):
        validate_summary(summary)


def test_evidence_has_stable_batch_and_distinct_executions(tmp_path: Path) -> None:
    now = datetime(2026, 12, 1, tzinfo=UTC)
    first = RunEvidence(
        "a" * 64,
        "run-one",
        "PASS",
        now,
        now,
        23,
        39,
        0,
        24_386_900,
        24_386_900,
        Decimal("123.45"),
        Decimal("123.45"),
    )
    second = RunEvidence(
        "a" * 64,
        "run-two",
        "PASS",
        now,
        now,
        24,
        39,
        0,
        24_386_900,
        24_386_900,
        Decimal("123.45"),
        Decimal("123.45"),
    )
    first_path = write_run_evidence(tmp_path, first)
    second_path = write_run_evidence(tmp_path, second)
    assert first_path != second_path
    assert (
        json.loads(first_path.read_text())["batch_id"]
        == json.loads(second_path.read_text())["batch_id"]
    )
    assert json.loads(first_path.read_text())["execution_id"] == "run-one"


def test_failed_run_cannot_be_published_as_pass(tmp_path: Path) -> None:
    now = datetime(2026, 12, 1, tzinfo=UTC)
    bogus = RunEvidence(
        "a" * 64, "run-one", "PASS", now, now, 23, 38, 1, 24_386_900, 24_386_900
    )
    with pytest.raises(EvidenceError, match="failed tests"):
        write_run_evidence(tmp_path, bogus)


def test_missing_amount_parity_cannot_be_published_as_pass(tmp_path: Path) -> None:
    now = datetime(2026, 12, 1, tzinfo=UTC)
    bogus = RunEvidence(
        "a" * 64, "run-one", "PASS", now, now, 23, 39, 0, 24_386_900, 24_386_900
    )
    with pytest.raises(EvidenceError, match="amount parity"):
        write_run_evidence(tmp_path, bogus)


def test_evidence_rejects_unsafe_execution_id(tmp_path: Path) -> None:
    now = datetime(2026, 12, 1, tzinfo=UTC)
    bogus = RunEvidence("a" * 64, "../secret", "FAIL", now, now, 0, 0, 1, 0, 0)
    with pytest.raises(EvidenceError, match="execution_id"):
        write_run_evidence(tmp_path, bogus)


def test_failed_dbt_skips_reconciliation_and_records_failure(tmp_path: Path) -> None:
    calls: list[str] = []

    class S3:
        def head_object(self, *, Bucket: str, Key: str) -> dict:
            manifest = json.loads(
                (
                    Path(__file__).resolve().parents[2] / "data/source_manifest.json"
                ).read_text()
            )
            item = next(item for item in manifest["files"] if item["s3_key"] == Key)
            return {"ContentLength": item["size_bytes"], "ETag": item["s3_etag"]}

    def fail_build() -> DbtRun:
        calls.append("build")
        raise RuntimeError("dbt failed")

    def read_summary() -> dict:
        calls.append("reconcile")
        return passing_summary()

    root = Path(__file__).resolve().parents[2]
    with pytest.raises(RuntimeError, match="dbt failed"):
        run_once(
            root / "data/source_manifest.json",
            S3(),
            fail_build,
            read_summary,
            tmp_path,
            "test-run",
        )
    assert calls == ["build"]
    artifact = json.loads((tmp_path / "test-run.json").read_text())
    assert artifact["status"] == "FAIL"
    assert artifact["failure_stage"] == "dbt"


def test_missing_source_skips_dbt(tmp_path: Path) -> None:
    class MissingS3:
        def head_object(self, *, Bucket: str, Key: str) -> dict:
            raise FileNotFoundError(Key)

    def must_not_build() -> DbtRun:
        raise AssertionError("dbt must not run")

    root = Path(__file__).resolve().parents[2]
    with pytest.raises(ManifestError, match="missing"):
        run_once(
            root / "data/source_manifest.json",
            MissingS3(),
            must_not_build,
            passing_summary,
            tmp_path,
            "missing-run",
        )
    artifact = json.loads((tmp_path / "missing-run.json").read_text())
    assert artifact["status"] == "FAIL"
    assert artifact["failure_stage"] == "preflight"


def test_successful_repeat_run_keeps_batch_but_changes_execution(
    tmp_path: Path,
) -> None:
    root = Path(__file__).resolve().parents[2]
    manifest = json.loads((root / "data/source_manifest.json").read_text())

    class S3:
        def head_object(self, *, Bucket: str, Key: str) -> dict:
            item = next(item for item in manifest["files"] if item["s3_key"] == Key)
            return {"ContentLength": item["size_bytes"], "ETag": item["s3_etag"]}

    def build() -> DbtRun:
        return DbtRun("test-invocation", 5.0, 12, 39, 0, tmp_path / "target")

    first_path = run_once(
        root / "data/source_manifest.json",
        S3(),
        build,
        passing_summary,
        tmp_path,
        "first",
    )
    second_path = run_once(
        root / "data/source_manifest.json",
        S3(),
        build,
        passing_summary,
        tmp_path,
        "second",
    )
    first = json.loads(first_path.read_text())
    second = json.loads(second_path.read_text())
    assert first["status"] == second["status"] == "PASS"
    assert first["batch_id"] == second["batch_id"]
    assert first["execution_id"] != second["execution_id"]
    assert first["source_rows"] == 24_386_900
