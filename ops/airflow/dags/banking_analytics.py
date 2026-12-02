"""Manually triggered validation of the static banking source snapshot."""

import hashlib
import logging
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from airflow.sdk import dag, get_current_context, task

from ops.reconciliation import validate_summary
from ops.run_dbt import run_dbt_build
from ops.run_evidence import RunEvidence, write_run_evidence
from ops.service import (
    DEFAULT_MANIFEST,
    ROOT,
    evidence_dir,
    publish_snowflake_evidence,
    read_quality_summary,
    s3_client,
)
from ops.source_manifest import load_manifest, verify_s3_objects


def _execution_id(run_id: str) -> str:
    return "airflow_" + hashlib.sha256(run_id.encode("utf-8")).hexdigest()[:24]


logger = logging.getLogger(__name__)


def record_failure(context: dict) -> None:
    """Keep a sanitized failure record after a task exhausts its retries."""
    run = context["dag_run"]
    source = context["ti"].xcom_pull(task_ids="preflight") or {}
    built = context["ti"].xcom_pull(task_ids="build") or {}
    record = RunEvidence(
        batch_id=source.get("batch_id"),
        execution_id=_execution_id(run.run_id),
        status="FAIL",
        started_at=run.start_date or datetime.now(UTC),
        finished_at=datetime.now(UTC),
        models_succeeded=built.get("models_succeeded", 0),
        tests_passed=built.get("tests_passed", 0),
        tests_failed=built.get("tests_failed", 0),
        source_rows=0,
        fact_rows=0,
        failure_stage=context["ti"].task_id,
        error_type=type(context.get("exception")).__name__,
    )
    try:
        write_run_evidence(evidence_dir(), record)
    except Exception:
        logger.error("Could not write local FAIL evidence for this DAG run.")
    try:
        publish_snowflake_evidence(record)
    except Exception:
        logger.error(
            "Could not publish FAIL evidence to Snowflake; local evidence was retained."
        )


@dag(
    dag_id="banking_analytics_on_demand",
    schedule=None,
    catchup=False,
    start_date=datetime(2026, 12, 1, tzinfo=UTC),
    max_active_runs=1,
    tags=["portfolio", "banking", "manual"],
)
def banking_pipeline():
    @task(
        retries=2,
        retry_delay=timedelta(minutes=2),
        execution_timeout=timedelta(minutes=5),
        on_failure_callback=record_failure,
    )
    def preflight() -> dict:
        source = verify_s3_objects(load_manifest(DEFAULT_MANIFEST), s3_client())
        context = get_current_context()
        return {
            "batch_id": source.batch_id,
            "execution_id": _execution_id(context["dag_run"].run_id),
            "started_at": datetime.now(UTC).isoformat(),
        }

    @task(
        retries=0,
        execution_timeout=timedelta(minutes=100),
        on_failure_callback=record_failure,
    )
    def build(source: dict) -> dict:
        target = evidence_dir() / "targets" / source["execution_id"]
        result = run_dbt_build(
            ROOT / "dbt_project", ROOT / "ops/airflow/secrets", target
        )
        return {
            "invocation_id": result.invocation_id,
            "models_succeeded": result.models_succeeded,
            "tests_passed": result.tests_passed,
            "tests_failed": result.tests_failed,
            "duration_seconds": result.duration_seconds,
        }

    @task(
        retries=0,
        execution_timeout=timedelta(minutes=10),
        on_failure_callback=record_failure,
    )
    def reconcile(built: dict) -> dict:
        result = validate_summary(read_quality_summary())
        return {
            "source_rows": result.source_rows,
            "fact_rows": result.fact_rows,
            "fraud_rows": result.fraud_rows,
            "source_amount": str(result.source_amount),
            "fact_amount": str(result.fact_amount),
            "fraud_amount": str(result.fraud_amount),
            "summary_generated_at": result.summary_generated_at,
        }

    @task(
        retries=0,
        execution_timeout=timedelta(minutes=2),
        on_failure_callback=record_failure,
    )
    def publish(source: dict, built: dict, checked: dict) -> str:
        record = RunEvidence(
            batch_id=source["batch_id"],
            execution_id=source["execution_id"],
            status="PASS",
            started_at=datetime.fromisoformat(source["started_at"]),
            finished_at=datetime.now(UTC),
            models_succeeded=built["models_succeeded"],
            tests_passed=built["tests_passed"],
            tests_failed=built["tests_failed"],
            source_rows=checked["source_rows"],
            fact_rows=checked["fact_rows"],
            source_amount=Decimal(checked["source_amount"]),
            fact_amount=Decimal(checked["fact_amount"]),
            fraud_rows=checked["fraud_rows"],
            fraud_amount=Decimal(checked["fraud_amount"]),
        )
        publish_snowflake_evidence(record)
        return str(write_run_evidence(evidence_dir(), record))

    source = preflight()
    built = build(source)
    checked = reconcile(built)
    publish(source, built, checked)


banking_pipeline()
