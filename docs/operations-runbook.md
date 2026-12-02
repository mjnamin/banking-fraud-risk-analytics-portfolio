# Phase 6 operations runbook

## Current status

The repository contains an offline PR workflow, a read-only S3 manifest preflight, a dbt result validator, reconciliation and evidence writers, and a four-task Airflow DAG. The DAG has **no schedule**. One manually triggered run completed on December 2, 2026 and was retained locally and in `BANKING_ANALYTICS.ANALYTICS.AIRFLOW_DBT_RUN_EVIDENCE`: PASS, 15 models, 55 tests passed, 0 failed, with source/fact row and amount parity. Power BI reads this history table; refreshing the report does not run the DAG.

## Source snapshot and idempotency

`data/source_manifest.json` records the two uploaded historical CSV objects in `us-east-2`, with exact byte sizes, local hashes, and observed S3 ETags. The third entry is a simulated incremental sample marked `not_uploaded`; the preflight deliberately excludes it. `HeadObject` checks the two historical keys and their size/ETag. A SHA-256 batch ID is derived from their canonical metadata. Repeating a run over the same snapshot keeps that batch ID but gets a new execution ID. No task uploads or copies source rows; Snowflake external tables read the existing S3 objects.

The manifest notes an S3 lifecycle action for the transaction object on **December 26, 2026**. Check the bucket's current lifecycle rule and object retention before enabling a run or relying on this pipeline after that date. Changing lifecycle settings requires a separate reviewed AWS action.

## Local checks (no cloud credentials)

From the repository root, install `ops/requirements-dev.txt` into a Python 3.12 virtual environment, then run:

```text
ruff check ops
python -m pytest ops/tests -q
```

The PR workflow also runs `dbt parse --no-partial-parse` with a copied sample profile and placeholder values. It uses `contents: read` permissions and no AWS/Snowflake secrets. `dbt compile` may contact the warehouse, so it is not part of the offline gate.

## One-time service access before a cloud run

1. Create a Snowflake service identity for dbt with an encrypted PKCS#8 key pair. Do not reuse `PBI_REPORTING_USER`. The role needs `USAGE` on `BANKING_INGEST_WH`, `BANKING_ANALYTICS`, and the `RAW`/`ANALYTICS` schemas; `SELECT` on the two external source tables and retained marts; and the model replacement privileges in `ANALYTICS` required by the existing dbt materializations. Review actual grants before applying them.
2. Provide AWS credentials to the local container with the exact read-only policy in [`ops/s3-preflight-policy.json`](../ops/s3-preflight-policy.json). Its `s3:GetObject` grant covers only the two historical keys needed by `HeadObject`; no S3 write or bucket listing is used. Without `s3:ListBucket`, a missing key may return 403 rather than 404, and the preflight reports either as missing or inaccessible.
3. Confirm the S3 manifest metadata still matches the objects. Confirm Snowflake warehouse auto-suspend and a spend limit. A full dbt build over 24.4 million rows uses warehouse compute and replaces the existing mart tables; an earlier attempt ran for 41 minutes before failing, so review the run cost before triggering it.

## Start the local Airflow environment

Docker Desktop is required and is installed on the user's machine. The Airflow Compose environment has been built and run. These commands show the local setup for a fresh environment.

```powershell
Copy-Item ops/.env.example ops/.env
New-Item -ItemType Directory -Path ops/airflow/secrets -Force
Copy-Item ops/profiles.yml.service.example ops/airflow/secrets/profiles.yml
```

Fill in `ops/.env` locally, provide scoped AWS credentials through the local environment or this ignored file, and place the encrypted Snowflake private key at `ops/airflow/secrets/key.p8`. Set its passphrase in `ops/.env`. Both the key and populated configuration are ignored by Git.

```powershell
docker compose -f ops/airflow/compose.yml build
docker compose -f ops/airflow/compose.yml up -d
```

Open `http://localhost:8080` and trigger **banking_analytics_on_demand** once. The four tasks run in order: `preflight` → `build` → `reconcile` → `publish`. `max_active_runs=1`; the dbt build has no automatic retry to avoid duplicate warehouse spend. The local standalone setup is for portfolio demonstration, not a hosted scheduler.

An alternative one-shot entry point is `python -m ops.service` with `DBT_PROFILES_DIR` pointing at a populated service profile and the same environment values. It uses the tested core runner without Airflow.

## Evidence and recovery

Successful runs write a JSON artifact under ignored `ops/airflow/state/evidence/` with batch ID, execution ID, timestamps, duration, dbt counts, source/fact counts and amounts, and fraud totals. Failed tasks write status `FAIL` and a failure stage without credentials or customer-level data. The dbt `run_results.json` stays under the per-execution target directory. Inspect and sanitize the artifacts before copying a dated result into public docs.

- **Missing or changed S3 object:** stop before dbt; confirm the bucket lifecycle and manifest versus object metadata. Never silently update the expected hash.
- **dbt failure:** inspect the task log and the per-run target directory; the reconciliation and success tasks remain blocked. Fix the underlying model or access issue, then trigger a new run.
- **Reconciliation failure:** compare the quality mart's source/fact count and amount differences; do not relabel a failed run as PASS.
- **Repeat run:** keep the same source batch ID, write a distinct execution artifact, and do not reupload the source.

Power BI reads validated run metadata from the Snowflake evidence table. Refresh Page 6 to query the latest recorded execution; use Airflow to start a new run. The local JSON artifact remains a separate retained copy for troubleshooting and audit.
