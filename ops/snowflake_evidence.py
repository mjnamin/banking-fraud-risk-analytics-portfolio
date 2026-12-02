"""Persist one sanitized, immutable summary per Airflow execution."""

from typing import Any

from ops.run_evidence import RunEvidence, validate_run_evidence

TABLE = "BANKING_ANALYTICS.ANALYTICS.AIRFLOW_DBT_RUN_EVIDENCE"

CREATE_TABLE = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    EXECUTION_ID VARCHAR(100) NOT NULL,
    BATCH_ID VARCHAR(64),
    STATUS VARCHAR(4) NOT NULL,
    STARTED_AT TIMESTAMP_TZ NOT NULL,
    FINISHED_AT TIMESTAMP_TZ NOT NULL,
    DURATION_SECONDS NUMBER(18, 3) NOT NULL,
    MODELS_SUCCEEDED NUMBER(10, 0) NOT NULL,
    TESTS_PASSED NUMBER(10, 0) NOT NULL,
    TESTS_FAILED NUMBER(10, 0) NOT NULL,
    FAILURE_STAGE VARCHAR(100),
    ERROR_TYPE VARCHAR(255),
    CREATED_AT TIMESTAMP_TZ DEFAULT CURRENT_TIMESTAMP()
)
"""

MERGE_EVIDENCE = f"""
MERGE INTO {TABLE} AS target
USING (
    SELECT
        %s::VARCHAR AS EXECUTION_ID,
        %s::VARCHAR AS BATCH_ID,
        %s::VARCHAR AS STATUS,
        %s::TIMESTAMP_TZ AS STARTED_AT,
        %s::TIMESTAMP_TZ AS FINISHED_AT,
        %s::NUMBER(18, 3) AS DURATION_SECONDS,
        %s::NUMBER(10, 0) AS MODELS_SUCCEEDED,
        %s::NUMBER(10, 0) AS TESTS_PASSED,
        %s::NUMBER(10, 0) AS TESTS_FAILED,
        %s::VARCHAR AS FAILURE_STAGE,
        %s::VARCHAR AS ERROR_TYPE
) AS source
ON target.EXECUTION_ID = source.EXECUTION_ID
WHEN NOT MATCHED THEN INSERT (
    EXECUTION_ID, BATCH_ID, STATUS, STARTED_AT, FINISHED_AT,
    DURATION_SECONDS, MODELS_SUCCEEDED, TESTS_PASSED, TESTS_FAILED,
    FAILURE_STAGE, ERROR_TYPE
) VALUES (
    source.EXECUTION_ID, source.BATCH_ID, source.STATUS, source.STARTED_AT,
    source.FINISHED_AT, source.DURATION_SECONDS, source.MODELS_SUCCEEDED,
    source.TESTS_PASSED, source.TESTS_FAILED, source.FAILURE_STAGE,
    source.ERROR_TYPE
)
"""


def _parameters(record: RunEvidence) -> tuple:
    duration = (record.finished_at - record.started_at).total_seconds()
    return (
        record.execution_id,
        record.batch_id,
        record.status,
        record.started_at,
        record.finished_at,
        round(duration, 3),
        record.models_succeeded,
        record.tests_passed,
        record.tests_failed,
        record.failure_stage,
        record.error_type,
    )


def publish_run_evidence(connection: Any, record: RunEvidence) -> None:
    """Create the evidence table if needed, then append this execution once."""
    validate_run_evidence(record)
    cursor = connection.cursor()
    try:
        cursor.execute(CREATE_TABLE)
        cursor.execute(MERGE_EVIDENCE, _parameters(record))
    finally:
        cursor.close()
