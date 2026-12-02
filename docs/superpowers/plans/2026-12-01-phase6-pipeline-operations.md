# Phase 6 Pipeline Operations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Validate, rerun, and observe the static S3 → Snowflake → dbt pipeline with an on-demand orchestration path and truthful run evidence.

**Architecture:** Keep pull-request checks offline. A single source manifest identifies the two already uploaded S3 objects. An on-demand Airflow DAG verifies that manifest, executes dbt against external tables, reconciles source to fact, and writes a sanitized run summary. No transaction reupload occurs.

**Tech Stack:** Python 3.12, pytest, Ruff, GitHub Actions, boto3, dbt 2.0.13/Snowflake, Docker Compose, Apache Airflow.

**Spec:** [Phase 6 operations design](../../phase6-operations-design.md)

## Global Constraints

- Work in a Phase 6 branch or isolated worktree; preserve the uncommitted Phase 5 report files in `Final`.
- PR validation uses no AWS or Snowflake credentials and does not run `dbt compile` or `dbt build`.
- Existing S3 objects and external tables remain the source. No upload, `COPY INTO`, or second native raw table.
- The initial DAG has `schedule=None` and `catchup=False`; no background warehouse workload is enabled.
- The Power BI reporting user is not the dbt service identity.
- Never commit populated `.env`, Snowflake keys, AWS credentials, Airflow metadata, dbt `target/`, or Power BI `.pbi/` state.

## Review Focus

- Missing S3 object: preflight must fail before invoking dbt (Task 2 test).
- Changed object metadata under an old batch ID: preflight must reject it (Task 2 test).
- Malformed manifest or empty object list: fail with a useful field name (Task 2 test).
- dbt failure after preflight: no success artifact or reconciliation run (Task 3 test).
- Rerun of one static snapshot: same source batch ID, distinct execution ID, no upload or append (Task 4 test).

---

### Task 1: Offline pull-request checks

**Files:** Create `.github/workflows/validate.yml`, `ops/requirements-dev.txt`, `ops/tests/test_ci_contract.py`; update `.gitignore` and `dbt_project/README.md`.

**Interfaces:** Consumes `dbt_project/profiles.yml.example`. Produces a GitHub Actions workflow that runs Ruff, pytest, and `dbt parse --no-partial-parse` with placeholder environment values and `permissions: contents: read`.

- [ ] **Step 1:** Write `test_ci_contract.py` to assert that the workflow has `pull_request`, read-only permissions, no cloud secret references, and only `dbt parse` in its dbt command step.
- [ ] **Step 2:** Run `pytest ops/tests/test_ci_contract.py -q`; expect a missing-workflow failure.
- [ ] **Step 3:** Add the workflow and pinned project-compatible Python dependencies. Copy `profiles.yml.example` to a temporary profile directory in CI; pass dummy account/user/role values. Add local commands to the dbt README.
- [ ] **Step 4:** Run Ruff, pytest, and a local dbt parse with dummy values; expect all green and no Snowflake connection attempt. Review the workflow YAML and Git diff for secret references.
- [ ] **Step 5:** Commit only Task 1 files on the Phase 6 branch.

### Task 2: Source manifest and preflight

**Files:** Create `ops/source_manifest.py`, `ops/tests/test_source_manifest.py`; copy and add the known region to the existing Phase 2 `data/source_manifest.json`; update `ops/requirements-dev.txt`.

**Interfaces:** `load_manifest(path: Path) -> SourceManifest` validates bucket, region, two named object keys, expected size and ETag/checksum. `verify_s3_objects(manifest: SourceManifest, s3_client) -> VerifiedSource` calls `head_object` for each key and returns a deterministic source batch ID. No object body is downloaded.

- [ ] **Step 1:** Test the valid two-object manifest, missing field, empty key, duplicate key, zero size, and changed ETag cases with a fake S3 client.
- [ ] **Step 2:** Run `pytest ops/tests/test_source_manifest.py -q`; expect missing-interface failures.
- [ ] **Step 3:** Implement parsing and read-only metadata verification. Define the batch ID as SHA-256 over canonical bucket, key, size, and ETag values in sorted order. Keep the non-secret source provenance manifest in Git; ignore credentials and run state.
- [ ] **Step 4:** Run the focused tests and Ruff; expect all green. Verify code contains no `put_object`, `upload_file`, or `copy_object` call.
- [ ] **Step 5:** Commit Task 2 files.

### Task 3: On-demand DAG and bounded failure behavior

**Files:** Create `ops/airflow/dags/banking_analytics.py`, `ops/airflow/compose.yml`, `ops/airflow/Dockerfile`, `ops/run_dbt.py`, `ops/tests/test_orchestration.py`; update `.gitignore`.

**Interfaces:** The DAG consumes `VerifiedSource`, calls `run_dbt_build(project_dir, profiles_dir, execution_id) -> DbtRun`, then `reconcile(run) -> Reconciliation`. It writes no success result if either step fails. The DAG has `schedule=None`, `catchup=False`, bounded retries and task timeouts.

- [ ] **Step 1:** Test DAG task order and disabled schedule; test subprocess nonzero exit preventing reconciliation and success publication.
- [ ] **Step 2:** Run `pytest ops/tests/test_orchestration.py -q`; expect missing-interface failures.
- [ ] **Step 3:** Implement Docker environment, DAG and dbt subprocess wrapper with explicit timeout. Use separate environment-provided Snowflake service credentials; never embed a key or password. The source task uses S3 `HeadObject` only.
- [ ] **Step 4:** Run tests, Ruff, `docker compose config`, and Airflow DAG import/list validation. Do not trigger the full-data DAG in this task.
- [ ] **Step 5:** Commit Task 3 files.

### Task 4: Reconciliation, run evidence, and controlled full run

**Files:** Create `ops/reconciliation.py`, `ops/run_evidence.py`, `ops/tests/test_run_evidence.py`, `docs/operations-runbook.md`; update `docs/powerbi/REPORT-GUIDE.md` only after report evidence can truthfully consume the artifact.

**Interfaces:** `reconcile` compares external source and fact row count, eligible/fraud count and amount using SQL with fixed denominators. `write_run_evidence` atomically writes a sanitized JSON summary keyed by source batch ID and unique execution ID, including dbt results, reconciliation, duration and status.

- [ ] **Step 1:** Test exact parity, count mismatch, amount mismatch, dbt-failure status, and repeat-run IDs. Assert failed runs cannot create a passing summary.
- [ ] **Step 2:** Run `pytest ops/tests/test_run_evidence.py -q`; expect missing-interface failures.
- [ ] **Step 3:** Implement the SQL queries, comparisons and atomic evidence writer. Document minimum AWS/Snowflake privileges, run command, failure recovery, and compute exposure.
- [ ] **Step 4:** Run the complete offline suite and validate a simulated success/failure artifact. Review the resulting evidence for credentials or customer-level data.
- [ ] **Step 5:** After the owner reviews service access and full-build cost, trigger one on-demand DAG run on the current X-Small warehouse. Compare the actual artifact to 24,386,900 transactions and 2,000 users, investigate any difference, and retain the dated result.
- [ ] **Step 6:** Commit code and sanitized evidence; update report status only if supported by a current persisted source that Power BI can read.

## Completion gate

One successful on-demand full run, matching reconciliation and retained evidence, plus a documented failure/recovery demonstration. A scheduled run is a separate decision for this immutable dataset; do not claim it before one executes successfully.
