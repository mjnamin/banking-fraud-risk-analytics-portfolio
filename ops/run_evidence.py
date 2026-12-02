"""Write sanitized, immutable per-execution pipeline evidence."""

import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path


class EvidenceError(ValueError):
    """A run summary is invalid or unsafe to publish."""


@dataclass(frozen=True)
class RunEvidence:
    batch_id: str | None
    execution_id: str
    status: str
    started_at: datetime
    finished_at: datetime
    models_succeeded: int
    tests_passed: int
    tests_failed: int
    source_rows: int
    fact_rows: int
    source_amount: Decimal | None = None
    fact_amount: Decimal | None = None
    fraud_rows: int | None = None
    fraud_amount: Decimal | None = None
    failure_stage: str | None = None
    error_type: str | None = None


def validate_run_evidence(record: RunEvidence) -> None:
    """Reject unsafe or inconsistent run summaries before publishing them."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", record.execution_id):
        raise EvidenceError("execution_id contains unsafe characters")
    if record.batch_id is not None and not re.fullmatch(
        r"[0-9a-f]{64}", record.batch_id
    ):
        raise EvidenceError("batch_id must be a SHA-256 hex digest")
    if record.status not in {"PASS", "FAIL"}:
        raise EvidenceError("status must be PASS or FAIL")
    if record.status == "PASS" and record.batch_id is None:
        raise EvidenceError("PASS requires a verified batch_id")
    if record.finished_at < record.started_at:
        raise EvidenceError("finished_at precedes started_at")
    if record.status == "PASS" and record.tests_failed:
        raise EvidenceError("Cannot publish PASS with failed tests")
    if record.status == "PASS" and (
        record.source_rows <= 0 or record.source_rows != record.fact_rows
    ):
        raise EvidenceError("Cannot publish PASS without source/fact row parity")
    if record.status == "PASS" and (
        record.source_amount is None
        or record.fact_amount is None
        or record.source_amount != record.fact_amount
    ):
        raise EvidenceError("Cannot publish PASS without source/fact amount parity")
    if record.status == "PASS" and record.tests_passed <= 0:
        raise EvidenceError("Cannot publish PASS without dbt tests")


def write_run_evidence(directory: Path, record: RunEvidence) -> Path:
    """Persist an allowlisted record; never include connection details or row data."""
    validate_run_evidence(record)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{record.execution_id}.json"
    if target.exists():
        raise EvidenceError(f"execution_id already exists: {record.execution_id}")
    payload = asdict(record)
    payload["started_at"] = record.started_at.isoformat()
    payload["finished_at"] = record.finished_at.isoformat()
    payload["duration_seconds"] = round(
        (record.finished_at - record.started_at).total_seconds(), 3
    )
    for field in ("source_amount", "fact_amount", "fraud_amount"):
        value = payload[field]
        payload[field] = str(value) if value is not None else None
    fd, temporary = tempfile.mkstemp(prefix=".run-", suffix=".json", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return target
