# Phase 6: Reproducible Pipeline Operations

## Current state

- The public synthetic CSV dataset has already landed once in a private S3 bucket. Snowflake external tables read those objects directly; native raw and clean bridge tables were retired after parity checks.
- dbt transforms the external-table rows into typed staging views, intermediate logic, star-schema marts, and aggregate marts. The first full build passed, but there is no retained current run artifact in this repository.
- The six-page Power BI project uses the Snowflake marts through DirectQuery. It shows the last persisted reconciliation snapshot and marks current dbt test evidence Unverified.
- The current dbt profile uses interactive Snowflake browser authentication, which cannot run unattended. No GitHub Actions, Docker environment, or orchestrator is present in `Final`.

## Goal and scope

Make the static full-data pipeline reproducible and observable without reuploading the dataset or claiming a scheduled production process before one has run. Separate low-cost pull-request validation from a manually triggered full-data operation. Keep cloud deployment and scheduling as explicit gates because a dbt build can use Snowflake compute and replace existing marts.

## Design

1. **PR validation (no cloud credentials):** lint and unit-test any new Python orchestration helpers; run `dbt parse --no-partial-parse` with placeholder profile environment values. `dbt compile` is excluded from this gate because it can connect to the warehouse. Use read-only GitHub token permissions.
2. **Source manifest:** record the two expected S3 object keys, sizes, ETags/checksums where available, and a batch ID derived from the manifest. A preflight validates both objects before any dbt build. It reads S3 metadata and does not upload or copy rows.
3. **On-demand orchestration:** a local Docker Compose Airflow environment with one DAG and `schedule=None`, `catchup=False`. DAG order: source preflight → dbt build → source/fact reconciliation → write a dated run summary. Retries and timeouts apply per task. A failed step prevents downstream success claims.
4. **Unattended authentication:** use a dedicated Snowflake service identity with key-pair authentication and least-privilege access when enabling automated runs. Keep the private key and AWS credentials outside Git, provided through environment/secret storage. Do not reuse the Power BI reporting user.
5. **Evidence:** retain a sanitized run artifact containing batch ID, timestamps, object metadata, dbt test counts, fact/source counts and amounts, duration, status, and failure stage. Make the report's dbt status truthful only after a current validated artifact is available through a supported model.

## Failure and recovery behavior

- Missing or changed source object: preflight fails before dbt.
- Malformed manifest: validation fails with a field-specific error.
- dbt failure: reconciliation and success publication are skipped; retry is bounded.
- Re-run of the same static snapshot: no second upload and no appended duplicate rows; the run records the same source batch ID and a new execution ID.
- Interrupted run: resume by rerunning the DAG; status remains failed/incomplete until all gates pass.

## Acceptance

- PR workflow passes locally and in GitHub with no Snowflake credentials or warehouse spend.
- Missing-object, malformed-manifest, dbt-failure, and repeat-run scenarios have focused tests.
- An on-demand full run completes on the existing X-Small warehouse, with row/amount reconciliation and a dated artifact. No schedule is claimed until the owner authorizes one and the scheduled run succeeds.
- Secrets and local Airflow state are excluded from Git. Documentation explains estimated compute exposure, manual trigger, recovery, and how Power BI evidence is updated.

## Decisions reserved for deployment

- Select the service identity and secret store, then grant the exact AWS/Snowflake privileges after reviewing the read-only preflight and dbt object writes.
- Choose whether any scheduled run is useful for this immutable dataset; the first deliverable remains on-demand.
