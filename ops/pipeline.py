"""Coordinate one idempotent run over the already-landed source snapshot."""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ops.reconciliation import validate_summary
from ops.run_dbt import DbtRun
from ops.run_evidence import RunEvidence, write_run_evidence
from ops.source_manifest import load_manifest, verify_s3_objects


def run_once(
    manifest_path: Path,
    s3_client: Any,
    build: Callable[[], DbtRun],
    read_summary: Callable[[], dict[str, Any]],
    evidence_dir: Path,
    execution_id: str,
    *,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> Path:
    """Verify source, build dbt, reconcile, then publish success or failure."""
    started_at = clock()
    stage = "preflight"
    batch_id = None
    dbt_run = None
    try:
        source = verify_s3_objects(load_manifest(manifest_path), s3_client)
        batch_id = source.batch_id
        stage = "dbt"
        dbt_run = build()
        stage = "reconciliation"
        reconciliation = validate_summary(read_summary())
        stage = "publish"
        return write_run_evidence(
            evidence_dir,
            RunEvidence(
                batch_id=batch_id,
                execution_id=execution_id,
                status="PASS",
                started_at=started_at,
                finished_at=clock(),
                models_succeeded=dbt_run.models_succeeded,
                tests_passed=dbt_run.tests_passed,
                tests_failed=dbt_run.tests_failed,
                source_rows=reconciliation.source_rows,
                fact_rows=reconciliation.fact_rows,
                source_amount=reconciliation.source_amount,
                fact_amount=reconciliation.fact_amount,
                fraud_rows=reconciliation.fraud_rows,
                fraud_amount=reconciliation.fraud_amount,
            ),
        )
    except Exception as exc:
        if stage != "publish":
            write_run_evidence(
                evidence_dir,
                RunEvidence(
                    batch_id=batch_id,
                    execution_id=execution_id,
                    status="FAIL",
                    started_at=started_at,
                    finished_at=clock(),
                    models_succeeded=dbt_run.models_succeeded if dbt_run else 0,
                    tests_passed=dbt_run.tests_passed if dbt_run else 0,
                    tests_failed=dbt_run.tests_failed if dbt_run else 0,
                    source_rows=0,
                    fact_rows=0,
                    failure_stage=stage,
                    error_type=type(exc).__name__,
                ),
            )
        raise
