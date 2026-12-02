# Phase 6 Power BI Evidence Page Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace Page 6's hard-coded dbt status with live Snowflake run evidence while preserving the existing data-quality KPI row above a new Airflow/dbt KPI row.

**Architecture:** Add the existing Snowflake evidence table as a standalone DirectQuery table in the PBIP semantic model. Add measures for the latest execution and its summary metrics, then bind Page 6 cards and run history to those measures/columns. Keep the five analytical pages and quality summary source unchanged.

**Tech Stack:** Power BI PBIP/PBIR JSON, TMDL, DAX, Power Query M, pytest, Power BI Desktop.

**Spec:** `docs/superpowers/specs/2026-12-02-phase6-powerbi-evidence-page-design.md`

## Global Constraints

- Preserve the six-page report navigation, existing transaction model, theme, and page 1–5 visuals.
- Keep the evidence table DirectQuery, consistent with the existing Snowflake-backed model.
- Do not change AWS, Snowflake, Airflow, or dbt objects or permissions as part of the report edit.
- Do not hard-code the successful run's values into DAX or report text; report values must come from the evidence table.
- Do not label a run as passing when status or test evidence is missing, stale, or failed.
- Keep the work local and uncommitted for review.

## Review Focus

- Empty evidence table: latest-run cards show a neutral no-evidence value, not a false pass.
- Failed execution: `FAIL` and observed test counts remain visible; conditional colors never imply pass.
- Equal finish timestamps: latest-run selection is deterministic using `CREATED_AT` as a tie-breaker.
- DirectQuery timestamp handling: visuals label stored timestamps as UTC.
- Long execution identifiers and many history rows: the table remains traceable and scrollable without clipping the page.

---

### Task 1: Add run evidence to the semantic model

**Files:**
- Create: `Banking_Fraud_Risk_Analytics.SemanticModel/definition/tables/AIRFLOW_DBT_RUN_EVIDENCE.tmdl`
- Modify: `Banking_Fraud_Risk_Analytics.SemanticModel/definition/model.tmdl`
- Modify: `Banking_Fraud_Risk_Analytics.SemanticModel/definition/tables/FCT_TRANSACTIONS.tmdl`
- Test: `ops/tests/test_powerbi_evidence_contract.py`

**Interfaces:**
- Consumes: `BANKING_ANALYTICS.ANALYTICS.AIRFLOW_DBT_RUN_EVIDENCE` created by `ops/snowflake_evidence.py`.
- Produces: standalone model table `AIRFLOW_DBT_RUN_EVIDENCE`; measures `Latest Run Status`, `Latest Run Test Summary`, `Latest Run Models`, `Latest Run Duration`, and `Latest Run Finished UTC`.

- [x] **Step 1: Write failing contract tests**
  - Assert the table definition contains the exact Snowflake database/schema/table path, DirectQuery mode, and required evidence columns.
  - Assert the hard-coded `dbt Evidence = "Unverified"` measure is absent and the five latest-run measures exist.
  - Assert `model.tmdl` references the evidence table.
- [x] **Step 2: Run the new tests and verify they fail because the table and measures are missing.**
- [x] **Step 3: Implement the table definition and latest-run measures.** Use `FINISHED_AT DESC, CREATED_AT DESC` for a deterministic latest row; return neutral `No evidence` or blank counts when the table has no rows. Leave transaction relationships unchanged.
- [x] **Step 4: Run `python -m unittest ops.tests.test_powerbi_evidence_contract -v`; verify all focused contracts pass.** The existing pytest suite is unavailable in this environment because pytest is not installed on the host or in the running Airflow container.

### Task 2: Rebuild Page 6 around run evidence

**Files:**
- Modify: `Banking_Fraud_Risk_Analytics.Report/definition/pages/portfolio_page_6/page.json`
- Modify: `Banking_Fraud_Risk_Analytics.Report/definition/pages/portfolio_page_6/visuals/*.json`
- Test: `ops/tests/test_powerbi_evidence_contract.py`

**Interfaces:**
- Consumes: Task 1 measures and evidence-table columns, plus the existing data-quality snapshot measures.
- Produces: Page 6 first-row quality cards; second-row run metrics for status, test counts, successful models, runtime, and finish time; then a newest-first history table with execution ID, status, finish time, models, tests, and duration.

- [x] **Step 1: Add failing layout contract checks** for the five KPI bindings, run-history fields, page canvas bounds, and removal of the `Unverified` card binding.
- [x] **Step 2: Run the focused tests and verify they fail on the current page.**
- [x] **Step 3: Reflow Page 6** to preserve the five original data-quality KPI cards in the first row, add latest-run metrics in a second row, and place run history above the retained reconciliation and diagnostics. Keep definitions and synthetic-data caveats readable; preserve the left navigation and page index.
- [x] **Step 4: Run `python -m unittest ops.tests.test_powerbi_evidence_contract -v`; verify all focused contracts pass.** The existing pytest suite remains unavailable in this environment.

### Task 3: Update report guidance and verify in Desktop

**Files:**
- Modify: `docs/powerbi/REPORT-GUIDE.md`
- Modify: `README.md` only if its `Unverified` description is still present after Page 6 is data-driven.

**Interfaces:**
- Consumes: redesigned Page 6 and its latest-run evidence definitions.
- Produces: documentation that describes the latest-run cards, run history, UTC timestamp, refresh behavior, and retained evidence source.

- [x] **Step 1: Update the guide** so it describes the new evidence experience and no longer says the current card is hard-coded `Unverified`.
- [x] **Step 2: Open/reload the PBIP in Power BI Desktop**, refresh the report/model as needed, and verify the known retained row displays PASS, 15 models, 55 passed tests, 0 failed tests, 2,601.511 seconds, and its UTC finish time.
- [ ] **Step 3: Inspect Page 6 for clipping; verify the original data-quality cards remain in row one and the run cards occupy row two; confirm reconciliation, diagnostics, and history still render with execution-ID traceability.**
- [x] **Step 4: Re-run `python -m unittest ops.tests.test_powerbi_evidence_contract -v`. Review the final diff and `git status`; do not commit or push.** The existing pytest suite remains unavailable in this environment.
