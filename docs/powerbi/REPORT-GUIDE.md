# Banking Fraud & Risk Analytics — report guide

This report follows the owner's six-page wireframes. It uses native Power BI visuals over the existing Snowflake/dbt star schema. All transaction analysis is historical and synthetic. Source period is displayed from the data on the quality page; 1991–2020 describes the dataset's year span, not thirty complete years.

## Pages

1. **Executive Overview:** six KPI cards, monthly confirmed fraud count and rate, fraud amount by channel, and transaction share versus fraud share by risk tier. Count and rate use separate aligned panels so their different scales are clear.
2. **Time & Channel Analysis:** hourly rate and volume, a full-width weekday/hour matrix, channel comparison, and monthly rate trend. The wider matrix improves readability across 24 hours.
3. **Merchant & Geography:** MCC count, fraud amount, highest qualified rate MCC, US state coverage; Top 10 MCC and state comparisons; merchant description detail. Rate rankings require at least 1,000 eligible transactions. Unknown and non-US states remain visible in comparisons.
4. **Risk Score Evaluation:** high-risk count, queue share, high-risk rate, fraud capture, high/low lift and fraud amount; score distribution and observed rate; cutoff capture/review curves; overlapping flag and tier comparisons. Score cutoffs run from 0 to 110 in steps of 10, matching the score's weights.
5. **High-Risk Review Queue:** high-risk transactions only, queue value and volume, and row-selected transaction details. Selecting a row updates the detail cards while the four queue summary cards retain the full filtered queue totals. The table shows transaction ID, timestamp, amount, channel, score and tier. Merchant category remains available for filtering and on the Merchant & Geography page; adding it to this DirectQuery transaction table caused a rendering error during Desktop validation. This is a historical analytical queue, not a live case management system. Native Power BI table reduction and scrolling can limit displayed rows; it is not an assertion that every eligible queue row is on screen.
6. **Pipeline Health & Data Quality:** latest Airflow/dbt status, test counts, successful models, runtime and finish time; recent execution history; persisted full-data reconciliation, field exceptions, profile matching, year coverage, definitions and limitations. Run evidence comes from `BANKING_ANALYTICS.ANALYTICS.AIRFLOW_DBT_RUN_EVIDENCE`. This page intentionally omits transaction slicers because the persisted evidence and quality summaries have no matching date/channel/MCC grain.

## KPI definitions

| Measure | Definition |
|---|---|
| Eligible transactions | Fact rows where IS_FRAUD is 0 or 1 |
| Confirmed fraud | Fact rows where IS_FRAUD is 1 |
| Fraud rate | Confirmed fraud / eligible transactions; undefined denominators stay blank |
| Confirmed fraud amount | Sum of valid AMOUNT values on confirmed fraud rows |
| Average fraud amount | Confirmed fraud amount / confirmed fraud rows with a valid amount |
| High-risk count | Eligible rows with RISK_LEVEL = High Risk |
| Queue share | High-risk count / eligible transactions with the risk-tier filter removed; retains date, channel and MCC context |
| High-risk fraud rate | Confirmed fraud / eligible volume within High Risk |
| Fraud capture | Confirmed fraud in High Risk / all confirmed fraud within the current report selection |
| Rate lift | Observed high-risk fraud rate / observed low-risk fraud rate |
| US state coverage | Eligible transactions whose merchant location is classified US_STATE / eligible transactions |
| Qualified MCC rate | MCC fraud rate only when eligible volume is at least 1,000 |
| Score cutoff capture | Fraud at or above cutoff / all fraud in current selection |
| Score cutoff review share | Eligible volume at or above cutoff / all eligible volume in current selection |

Filters are page-local. Date, channel and MCC use related dimensions; risk tier uses the fact. Cross-selection stays within each page. On the queue page, High Risk is also a page filter. A contradictory risk-tier selection can therefore produce an empty queue.

## Model additions

Report-only DAX measures, a fact hour calculation and relationship to DIM_TIME, a month-start field in DIM_DATE, and exposure of existing merchant category/description/location classification fields. Four tiny local selector tables support cutoff, indicator and quality displays. `AIRFLOW_DBT_RUN_EVIDENCE` is a standalone DirectQuery table with latest-run measures and no relationship to transaction facts. Refreshing the report re-queries Snowflake; it does not trigger Airflow or dbt. No scheduled refresh or warehouse resize is configured.

## Evidence and limitations

The latest retained manual Airflow run completed on December 2, 2026 and wrote one evidence row to Snowflake and a sanitized local JSON artifact. Its recorded result is PASS, with 15 models, 55 tests passed, 0 tests failed, and 2,601.511 seconds of runtime. The same record reports 24,386,900 source rows and 24,386,900 fact rows with amount parity. Page 6 reads these values from Snowflake rather than hard-coding them. Run timestamps are labeled UTC. The report is read-only with respect to orchestration: use Airflow to trigger a new run.

The report's Page 6 source definitions and visual bindings have local contract checks. Reopen the PBIP in Power BI Desktop and confirm the rendered result after edits; source files alone do not prove the visual rendered or the Snowflake query refreshed. Rounded cards are presentation values, not independent SQL verification.

The score is hand-authored, uncalibrated and evaluated retrospectively on the same dataset used to define amount thresholds. It is not a trained model, an out-of-sample result or a fraud probability. Indicator groups overlap. Large merchant identifiers were inherited as numeric columns; do not use rounded display identifiers as join keys. Technical relationships use merchant surrogate keys.

## Portfolio presentation recommendations

- Export a readable screenshot of each page and feature the overview in the GitHub README.
- Record a 60–90 second walkthrough: select a period/channel, explain rate versus volume, inspect a cutoff, and select a queue row.
- Include one architecture diagram showing S3 → Snowflake external/raw layer → dbt star schema → Power BI.
- Retain a dated dbt run artifact and source reconciliation evidence before presenting a green test badge.
- Explain the threshold tradeoff in the README: higher score cutoffs reduce review volume while potentially missing more confirmed fraud.
- Keep the merchant mapping coverage visible and document the mapping source. A large Unmapped group is an improvement opportunity, not a category to hide.
- Commit PBIP/PBIR/TMDL source and theme files; exclude .pbi caches, credentials and local connection state. Review connection identifiers before public publication.

## Opening

Open `dashboards/powerbi/Banking_Fraud_Risk_Analytics.pbip` in Power BI Desktop. Trust the file only if you trust its local report/model definitions. Snowflake authentication stays in Desktop's credential store. If Power BI asks to initialize the four small local selector tables, use its load/refresh prompt; this is not an import of the transaction dataset.

