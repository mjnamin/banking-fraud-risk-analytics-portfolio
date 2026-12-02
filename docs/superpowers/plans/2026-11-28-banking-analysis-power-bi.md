# Banking Analysis and Power BI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Deliver a reconciled, documented Power BI report over the Snowflake dbt star schema and make it the portfolio's primary BI experience while preserving Tableau assets in an archive.

**Architecture:** Connect Power BI Desktop directly to the curated dbt marts, using the three required analysis dimensions (date, channel, merchant) and the transaction fact. Define explicit DAX measures, design three report pages, and independently reconcile the measures with Snowflake SQL. Evaluate Import and DirectQuery within the one-session X-Small compute limit; archive Tableau only after the report and screenshots pass acceptance.

**Tech Stack:** Power BI Desktop, Snowflake connector, Snowflake SQL, DAX, dbt star schema, Markdown, PNG screenshots.

**Spec:** `docs/superpowers/specs/2026-11-28-banking-analysis-power-bi-design.md`

## Global Constraints

- Data is synthetic portfolio data, not production banking performance.
- Keep the fact grain at one source transaction; do not deduplicate without an approved key/rule.
- Treat `risk_score` as a hand-authored heuristic, never a calibrated probability.
- Treat `is_fraud` as retrospective outcome information, not information available in a live review queue.
- Use only one manually run Power BI/ Snowflake evaluation session on the existing X-Small warehouse; do not resize it, schedule refresh, or repeat a full-data evaluation without renewed owner approval.
- Do not commit credentials, copy the full source dataset into the repository, delete Tableau files, or push to GitHub.
- Archive Tableau workbook/screenshots only after Power BI acceptance criteria pass; keep the archive recoverable.
- Exclude `DIM_USER` and customer-level attributes from the report unless an owner-approved analysis need emerges.

## Review Focus

- Empty or zero denominator: DAX must return blank safely, and report visuals must not imply a 0% rate when there is no eligible population.
- Null/nonbinary fraud labels: exclude them from eligible KPI denominators and surface their count on the validation page.
- Missing/invalid amounts: disclose amount coverage and use a consistent valid-amount denominator for dollar KPIs.
- Unknown, non-US, online, or missing merchant locations: do not imply a complete US map or customer geography.
- Risk and fraud semantics: keep historical fraud outcomes visually separate from risk-tier review volume and label the score heuristic.

---

### Task 1: Confirm Snowflake mart metadata and prepare reconciliation SQL

**Files:**
- Create: `sql/power_bi_kpi_reconciliation.sql`
- Create: `docs/kpi_dictionary.md`
- Create: `docs/power_bi_validation.md` (initial SQL results; completed in Task 4)

**Interfaces:**
- Consumes: Snowflake marts `BANKING_ANALYTICS.ANALYTICS.FCT_TRANSACTIONS`, `DIM_DATE`, `DIM_CHANNEL`, `DIM_MERCHANT`, and retained validation metadata if it exists.
- Produces: explicit KPI formulas and an independent SQL result set for the Power BI measures.

- [ ] Inspect the retained `DATA_QUALITY_CHECKS` table columns and available Snowflake query/build evidence; record whether it supports freshness or only point-in-time status.
- [ ] Write the KPI dictionary with eligibility, amount-validity, numerator/denominator, formatting, and semantic notes exactly matching the approved design.
- [ ] Write one bounded SQL script that returns the required aggregate KPIs and grouped values used by the report. Include label validity, amount coverage, date coverage, risk-tier volume/fraud rate/capture, and segments by channel, MCC, hour, and supported merchant location.
- [ ] Execute the reconciliation SQL once within the allowed on-demand X-Small evaluation session; save the observed results in a dated local artifact or screenshots, not a new Snowflake table. Keep grouped result sets limited to the categories needed by the report.
- **Expected:** the query completes without resizing the warehouse and its overall measures reconcile to the audited baseline: 24,386,900 transactions; 29,757 fraud rows; 0.1220% fraud rate; $1,064,098,117.16 transaction amount; $3,231,338.63 fraud amount; $108.59 average fraud amount; 174,007 High Risk rows; 1.9292% High Risk fraud rate; 11.28% high-risk fraud capture. Any difference is explained before using the KPI.

### Task 2: Connect Power BI and establish the semantic model

**Files:**
- Create: `power_bi/Banking_Fraud_Risk_Analytics.pbip` and its generated project folder, or a PBIX only if the installed Desktop cannot save PBIP.
- Modify: `docs/power_bi_setup.md`

**Interfaces:**
- Consumes: Snowflake mart identifiers and KPI dictionary from Task 1.
- Produces: a saved Power BI project with a selected storage mode and a star-shaped model.

- [ ] Connect Power BI Desktop to the existing Snowflake account and `BANKING_ANALYTICS.ANALYTICS` schema using the user's secure sign-in flow; do not store credentials in project files.
- [ ] Evaluate Import and DirectQuery using the approved one-session X-Small limit and representative page queries; select the mode that meets responsiveness without exceeding the guardrail. Stop if another full-data run, warehouse resize, or broader authorization is needed.
- [ ] Load the fact and only dimensions needed for report visuals: `DIM_DATE`, `DIM_CHANNEL`, `DIM_MERCHANT`. Do not load `DIM_USER` for this design.
- [ ] Create one-to-many, single-direction relationships on `date_key`, `channel_key`, and `merchant_key`; hide technical keys and implicit aggregations; mark the date table if supported by the selected project format.
- [ ] Add explicit DAX measures matching `docs/kpi_dictionary.md`, using `DIVIDE` or equivalent safe denominator handling and consistent amount-validity rules.
- [ ] Manually inspect a no-eligible-row filter state and confirm rate measures are blank rather than misleading zeroes; inspect null/nonbinary labels and invalid/missing amounts and confirm their excluded counts and denominators match Task 1 SQL.
- [ ] Save the project under `power_bi/` and document Snowflake account/database/schema/warehouse settings without credentials.
- **Expected:** a reopenable Power BI project, three correct active dimension-to-fact relationships, no customer dimension, no secrets, and an Import/DirectQuery decision supported by the observed evaluation.

### Task 3: Build the three Power BI report pages

**Files:**
- Modify: `power_bi/Banking_Fraud_Risk_Analytics.pbip` project artifacts.
- Create: `power_bi/screenshots/executive_overview.png`
- Create: `power_bi/screenshots/risk_patterns.png`
- Create: `power_bi/screenshots/data_quality_validation.png`

**Interfaces:**
- Consumes: semantic model and DAX measures from Task 2.
- Produces: accessible report pages and reviewable screenshots.

- [ ] Build **Executive Overview** with transaction/fraud volume, fraud rate/value, fraud value rate, date range, transaction trend, and a concise interpretation.
- [ ] Build **Risk and Fraud Patterns** with risk-tier volume/rate/capture together, plus channel, MCC, hour, and supported merchant geography; use bars/lines for rate comparisons and include sample counts.
- [ ] Build **Data Quality and Validation** with verified model status, label/amount/location coverage, test/reconciliation evidence, and validation date. Call it a point-in-time snapshot unless persisted run history is confirmed.
- [ ] Apply accessible color contrast, legible labels, and clear synthetic-data, retrospective-label, heuristic-score, geography-coverage, and small-group notes.
- [ ] Verify unknown, online, non-US, and missing merchant locations remain distinguishable, and that no map implies complete US coverage.
- [ ] Save one PNG screenshot per page after checking titles, filters, denominators, tooltip content, and readable layout.
- **Expected:** three saved report pages with no label leakage into a purported live queue, no probability claims, and no unsupported or unqualified geography visualization.

### Task 4: Reconcile report measures and finalize docs

**Files:**
- Modify: `docs/power_bi_setup.md`
- Modify: `docs/kpi_dictionary.md`
- Modify: `README.md`
- Modify: `docs/power_bi_validation.md`

**Interfaces:**
- Consumes: report pages from Task 3 and independent Snowflake result from Task 1.
- Produces: documented evidence for every displayed KPI and local portfolio navigation to the new Power BI deliverable.

- [ ] Compare each displayed overall KPI and grouped value to the independent Snowflake query result, using the documented display rounding; record any exact exceptions with an explanation.
- [ ] Document connector setup, chosen storage mode, refresh behavior, report page descriptions, KPI definitions, data limitations, and reproducibility steps without any secret values.
- [ ] Update the README to present Power BI as the current dashboard and link its screenshots/project instructions. Keep existing Tableau paths valid until Task 5 moves the files.
- **Expected:** every report measure matches its Snowflake counterpart at displayed precision, and setup/validation notes let a reviewer understand the source, refresh model, and limitations.

### Task 5: Archive the prior Tableau deliverable

**Files:**
- Move: `tableau/dashboards.twb` to `archive/tableau/dashboards.twb`
- Move: `tableau/Screenshots/*` to `archive/tableau/Screenshots/`
- Modify: `README.md`

**Interfaces:**
- Consumes: accepted Power BI report, screenshots, and validation evidence from Tasks 2-4.
- Produces: one primary BI experience with prior Tableau work preserved for reference.

- [ ] Create the archive directories and move the Tableau workbook plus its three screenshots without modifying file contents.
- [ ] Update repository links and structure descriptions so the active workflow points to Power BI and the archive is clearly marked as historical.
- [ ] Confirm the original workbook and all three screenshots exist at the archive destinations, README links resolve locally, and no customer-level demographics or historical fraud outcomes appear in a purported live-review queue.
- **Expected:** Power BI is the only dashboard presented as current; the prior Tableau workbook and screenshots remain recoverable, and no asset is permanently deleted.

### Task 6: Final review and handoff

**Files:**
- Review: all Task 1-5 artifacts and changed README links.

**Interfaces:**
- Consumes: completed Phase 5 deliverables.
- Produces: final status with local paths, reconciliation evidence, storage-mode rationale, and any limitations.

- [ ] Reopen the saved Power BI project and inspect all three pages and relationships.
- [ ] Re-run only local/report checks; do not rerun full-data Snowflake queries unless they fit the already-approved single session. No tests are added or run unless separately requested; reconciliation and visual review are the phase's required verification.
- [ ] Confirm no credentials, raw dataset copy, publication, or Snowflake scheduled refresh was introduced.
- **Expected:** the design's acceptance criteria are met and the local project is ready for owner review; GitHub remains unchanged.