# Phase 6 Power BI Evidence Page Design

## Intent

Redesign Page 6 so a reader can see the latest Airflow/dbt run outcome, test counts, and elapsed time at a glance, while keeping the page's source reconciliation, quality diagnostics, definitions, and synthetic-data caveats. The current single-word `Unverified` measure is hard-coded and does not use the retained Phase 6 run evidence.

## Goals

- Show the latest run status, dbt test pass/fail counts, successful model count, duration, and finish time from `BANKING_ANALYTICS.ANALYTICS.AIRFLOW_DBT_RUN_EVIDENCE`.
- Show retained run history in a table, newest first, with execution ID, status, finish time, models, tests, and duration.
- Keep source-to-fact reconciliation and the useful profile, exception, and period coverage checks visible on the same page.
- Preserve the six-page report navigation, existing transaction model, theme, and page 1–5 visuals.
- Keep the evidence table DirectQuery, consistent with the existing Snowflake-backed model.

## Non-goals and anti-goals

- Do not change AWS, Snowflake, Airflow, or dbt objects or permissions as part of the report edit.
- Do not replace dbt models or alter existing transaction analysis measures.
- Do not hard-code the successful run's values into DAX or report text; report values must come from the evidence table.
- Do not label a run as passing when status or test evidence is missing, stale, or failed.
- Do not claim that a Power BI page refresh triggers Airflow or dbt.

## Approaches considered

1. **Combined operations and quality page (selected):** preserve the five existing data-quality KPI cards in the first row, put five latest-run KPIs in a second row, then show run history and compacted quality diagnostics below. This keeps both KPI groups visible without expanding navigation or losing quality context.
2. **Two separate pages:** create a run-monitor page and retain the current quality page. This gives both subjects more room but adds navigation and changes the existing six-page report structure.
3. **Run-monitor-only Page 6:** focus the page on Airflow/dbt history and remove most data-quality diagnostics. This makes operations prominent but discards context users currently get on Page 6.

The combined page is the selected choice because the report is already six pages and the run evidence directly complements the existing validation content. After reviewing the first implementation, the user clarified that the existing quality cards must remain in their own row above the new run cards.

## Proposed page structure

- Keep the existing left navigation and overall 1440×900 canvas.
- Update the title/subtitle to describe pipeline run evidence and data quality.
- Keep the first KPI row for the existing `Fact Rows Snapshot`, `Eligible Rows Snapshot`, `Profile Match Snapshot`, `Unknown Location Snapshot`, and `Date Coverage Snapshot` measures.
- Add a second KPI row for latest status, tests passed/failed, models succeeded, runtime, and finish time.
- Add a recent-run table below both KPI rows, driven by the evidence table; retain a sortable execution ID and timestamp for traceability.
- Reflow the existing persisted source-to-fact reconciliation and data-quality diagnostics below the run section. Keep metric definitions and synthetic-data limitations in a compact footer area on the 1440×900 canvas.
- Remove the hard-coded `dbt Evidence` measure and replace it with measures/columns backed by the evidence table. Use an explicit UTC label for persisted timestamps to avoid misleading local-time conversion.

## Data and behavior

The evidence table contains one record per execution, keyed by `EXECUTION_ID`, with `STATUS`, `STARTED_AT`, `FINISHED_AT`, `DURATION_SECONDS`, `MODELS_SUCCEEDED`, `TESTS_PASSED`, `TESTS_FAILED`, and failure metadata. Latest-run cards select the record with the greatest `FINISHED_AT`; run-history rows remain individually traceable. A failed run must display `FAIL` and its observed counts, never a green/pass state. An empty table should display a neutral no-evidence state.

The current retained run is evidence for validation only: PASS, 15 models, 55 tests passed, 0 failed, 2,601.511 seconds, finished 2026-12-02 18:39:19 UTC. These numbers are for cross-checking the model result, not values to hard-code.

## Constraints and acceptance

- Use the existing PBIP/TMDL source and existing Snowflake connection; preserve unrelated working-tree changes.
- The reporting role already has read access to the evidence table and the table is visible in Power BI after its cache was cleared.
- Reopen the project in Power BI Desktop and verify that the evidence table resolves, the latest row shows the known retained run values, the status/count labels are readable, and existing quality visuals still render.
- Do not save or publish to a shared Power BI workspace. Keep the work local and uncommitted for review.

## Builder decisions

- The user requested latest status, test counts, and runtime, and said the current one-word card cannot fit the needed evidence.
- The user asked for a full Page 6 redesign after the Snowflake/dbt work; no reply to the layout preference question arrived during the initial wait. A combined single-page layout is therefore used as the provisional default for review.
- The user clarified that the existing five data-quality KPI cards must remain in the first row and the new Airflow/dbt KPIs must form a separate second row. The initial implementation incorrectly repurposed the quality cards; the corrected layout restores their original measure bindings and compacts the visuals below them.
- Exact visual sizing and formatting remain implementation choices, provided the acceptance criteria above are met.
