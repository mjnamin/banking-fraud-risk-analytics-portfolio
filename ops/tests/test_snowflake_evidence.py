from datetime import UTC, datetime
from decimal import Decimal

from ops.run_evidence import EvidenceError, RunEvidence
from ops.snowflake_evidence import publish_run_evidence


class RecordingCursor:
    def __init__(self) -> None:
        self.executions: list[tuple[str, tuple | None]] = []

    def execute(self, statement: str, parameters: tuple | None = None) -> None:
        self.executions.append((statement, parameters))

    def close(self) -> None:
        pass


class RecordingConnection:
    def __init__(self) -> None:
        self.recording_cursor = RecordingCursor()

    def cursor(self) -> RecordingCursor:
        return self.recording_cursor


def test_run_evidence_is_created_once_and_inserted_immutably() -> None:
    started = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
    finished = datetime(2026, 12, 2, 12, 8, tzinfo=UTC)
    record = RunEvidence(
        "a" * 64,
        "airflow_run_1",
        "PASS",
        started,
        finished,
        5,
        39,
        0,
        24_386_900,
        24_386_900,
        Decimal("123.45"),
        Decimal("123.45"),
    )
    connection = RecordingConnection()

    publish_run_evidence(connection, record)

    create_sql, _ = connection.recording_cursor.executions[0]
    merge_sql, parameters = connection.recording_cursor.executions[1]
    assert (
        "CREATE TABLE IF NOT EXISTS BANKING_ANALYTICS.ANALYTICS.AIRFLOW_DBT_RUN_EVIDENCE"
        in create_sql
    )
    assert "WHEN NOT MATCHED THEN INSERT" in merge_sql
    assert "WHEN MATCHED" not in merge_sql
    assert parameters == (
        "airflow_run_1",
        "a" * 64,
        "PASS",
        started,
        finished,
        480.0,
        5,
        39,
        0,
        None,
        None,
    )


def test_invalid_pass_is_rejected_before_snowflake_writes() -> None:
    started = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
    record = RunEvidence(
        "a" * 64,
        "airflow_run_failed_tests",
        "PASS",
        started,
        started,
        5,
        38,
        1,
        24_386_900,
        24_386_900,
        Decimal("123.45"),
        Decimal("123.45"),
    )
    connection = RecordingConnection()

    try:
        publish_run_evidence(connection, record)
    except EvidenceError:
        pass
    else:
        raise AssertionError("a PASS with failed dbt tests must be rejected")

    assert connection.recording_cursor.executions == []
