"""Read and validate the dbt source-to-fact quality mart."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

SUMMARY_SQL = """
select source_fact_reconciliation_status,
       source_transaction_count, fact_transaction_count,
       transaction_count_difference,
       source_transaction_amount, fact_transaction_amount,
       transaction_amount_difference,
       source_confirmed_fraud_count, fact_confirmed_fraud_count,
       fraud_count_difference,
       source_confirmed_fraud_amount, fact_confirmed_fraud_amount,
       fraud_amount_difference, summary_generated_at
from BANKING_ANALYTICS.ANALYTICS.AGG_DATA_QUALITY_SUMMARY
"""


class ReconciliationError(RuntimeError):
    """The latest dbt summary does not demonstrate source/fact parity."""


@dataclass(frozen=True)
class Reconciliation:
    source_rows: int
    fact_rows: int
    fraud_rows: int
    source_amount: Decimal
    fact_amount: Decimal
    fraud_amount: Decimal
    summary_generated_at: str


def fetch_summary(connection: Any) -> dict[str, Any]:
    """Fetch exactly one quality row from the most recent dbt build."""
    cursor = connection.cursor()
    try:
        cursor.execute(SUMMARY_SQL)
        row = cursor.fetchone()
        if row is None or cursor.fetchone() is not None:
            raise ReconciliationError("Expected exactly one quality summary row")
        return {
            column[0].upper(): value
            for column, value in zip(cursor.description, row, strict=True)
        }
    finally:
        cursor.close()


def validate_summary(summary: dict[str, Any]) -> Reconciliation:
    """Require zero count/amount differences and a passing dbt status."""
    if summary.get("SOURCE_FACT_RECONCILIATION_STATUS") != "PASS":
        raise ReconciliationError("SOURCE_FACT_RECONCILIATION_STATUS is not PASS")
    for field in (
        "TRANSACTION_COUNT_DIFFERENCE",
        "TRANSACTION_AMOUNT_DIFFERENCE",
        "FRAUD_COUNT_DIFFERENCE",
        "FRAUD_AMOUNT_DIFFERENCE",
    ):
        if Decimal(str(summary.get(field, "NaN"))) != 0:
            raise ReconciliationError(f"{field} is not zero")
    if int(summary["SOURCE_TRANSACTION_COUNT"]) != int(
        summary["FACT_TRANSACTION_COUNT"]
    ):
        raise ReconciliationError(
            "SOURCE_TRANSACTION_COUNT differs from FACT_TRANSACTION_COUNT"
        )
    if Decimal(str(summary["SOURCE_TRANSACTION_AMOUNT"])) != Decimal(
        str(summary["FACT_TRANSACTION_AMOUNT"])
    ):
        raise ReconciliationError(
            "SOURCE_TRANSACTION_AMOUNT differs from FACT_TRANSACTION_AMOUNT"
        )
    if int(summary["SOURCE_CONFIRMED_FRAUD_COUNT"]) != int(
        summary["FACT_CONFIRMED_FRAUD_COUNT"]
    ):
        raise ReconciliationError(
            "SOURCE_CONFIRMED_FRAUD_COUNT differs from FACT_CONFIRMED_FRAUD_COUNT"
        )
    if Decimal(str(summary["SOURCE_CONFIRMED_FRAUD_AMOUNT"])) != Decimal(
        str(summary["FACT_CONFIRMED_FRAUD_AMOUNT"])
    ):
        raise ReconciliationError(
            "SOURCE_CONFIRMED_FRAUD_AMOUNT differs from FACT_CONFIRMED_FRAUD_AMOUNT"
        )
    rows = int(summary["SOURCE_TRANSACTION_COUNT"])
    if rows <= 0:
        raise ReconciliationError("SOURCE_TRANSACTION_COUNT must be positive")
    return Reconciliation(
        source_rows=rows,
        fact_rows=int(summary["FACT_TRANSACTION_COUNT"]),
        fraud_rows=int(summary["SOURCE_CONFIRMED_FRAUD_COUNT"]),
        source_amount=Decimal(str(summary["SOURCE_TRANSACTION_AMOUNT"])),
        fact_amount=Decimal(str(summary["FACT_TRANSACTION_AMOUNT"])),
        fraud_amount=Decimal(str(summary["SOURCE_CONFIRMED_FRAUD_AMOUNT"])),
        summary_generated_at=str(summary.get("SUMMARY_GENERATED_AT") or "unknown"),
    )
