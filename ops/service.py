"""Cloud adapters for the on-demand portfolio pipeline."""

import argparse
import os
import uuid
from pathlib import Path

from ops.pipeline import run_once
from ops.reconciliation import fetch_summary
from ops.run_dbt import run_dbt_build
from ops.run_evidence import RunEvidence
from ops.source_manifest import load_manifest
from ops.snowflake_evidence import publish_run_evidence

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data/source_manifest.json"


def required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Set {name} before running the pipeline")
    return value


def evidence_dir() -> Path:
    return Path(os.environ.get("PIPELINE_EVIDENCE_DIR", ROOT / "ops/evidence"))


def s3_client():
    import boto3

    manifest = load_manifest(DEFAULT_MANIFEST)
    return boto3.client("s3", region_name=manifest.region)


def snowflake_connection():
    import snowflake.connector

    return snowflake.connector.connect(
        account=required_env("SNOWFLAKE_ACCOUNT"),
        user=required_env("SNOWFLAKE_USER"),
        role=required_env("SNOWFLAKE_ROLE"),
        warehouse=required_env("SNOWFLAKE_WAREHOUSE"),
        database="BANKING_ANALYTICS",
        schema="ANALYTICS",
        authenticator="SNOWFLAKE_JWT",
        private_key_file=required_env("SNOWFLAKE_PRIVATE_KEY_PATH"),
        private_key_file_pwd=required_env("SNOWFLAKE_PRIVATE_KEY_PASSPHRASE"),
        client_session_keep_alive=False,
    )


def publish_snowflake_evidence(record: RunEvidence) -> None:
    connection = snowflake_connection()
    try:
        publish_run_evidence(connection, record)
    finally:
        connection.close()


def read_quality_summary() -> dict:
    connection = snowflake_connection()
    try:
        return fetch_summary(connection)
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the existing S3 → Snowflake → dbt pipeline once"
    )
    parser.add_argument("--execution-id", default=uuid.uuid4().hex)
    arguments = parser.parse_args()
    profiles_dir = Path(required_env("DBT_PROFILES_DIR"))
    target_dir = evidence_dir() / "targets" / arguments.execution_id
    path = run_once(
        DEFAULT_MANIFEST,
        s3_client(),
        lambda: run_dbt_build(ROOT / "dbt_project", profiles_dir, target_dir),
        read_quality_summary,
        evidence_dir(),
        arguments.execution_id,
    )
    print(path)


if __name__ == "__main__":
    main()
