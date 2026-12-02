# Banking Analysis and Power BI Design

## Intent

Build an interview-ready banking fraud analysis report in Power BI, grounded in the full-data dbt star schema in Snowflake. It should help a fraud operations analyst understand historical fraud patterns and help a risk manager evaluate the rule-based triage score, while making definitions, denominator choices, validation, and limitations visible. This remains a synthetic portfolio demonstration, not a production bank system.

## Goals

- Establish a concise KPI dictionary with auditable denominators and formulas.
- Deliver three report pages: executive overview, risk and fraud patterns, and data quality/validation.
- Connect the semantic model to the curated dbt star schema: `FCT_TRANSACTIONS`, `DIM_DATE`, `DIM_CHANNEL`, `DIM_MERCHANT`, and only dimensions needed by a visual.
- Reconcile displayed KPIs to independent Snowflake SQL over the same full-data models.
- Make risk score and confirmed fraud status semantics explicit; rates always appear with relevant volumes.
- Save a reproducible Power BI project and review screenshots in the repository, with no credentials or dataset copy committed.

## Non-goals

- Publishing a Power BI Service workspace, scheduled refresh, or a live operational fraud queue.
- Training a classifier or describing the rule score as a fraud probability.
- Treating historical fraud labels as information available at review time.
- Adding dbt models or changing the Snowflake pipeline unless Phase 5 reveals a blocker and the owner approves expanded scope.
- Exposing customer-level demographic or financial attributes without a demonstrated analysis need.

## Constraints and current state

- Existing dbt build succeeded with 8 models and 39 tests; full-data parity was verified at 24,386,900 transactions and 2,000 users with zero row-value mismatches before the legacy bridge tables were removed.
- The fact grain is one row per source transaction. The source has no native transaction ID; the dbt key derives from source file and row position.
- `FCT_TRANSACTIONS` includes `is_fraud`, `risk_score`, `risk_level`, transaction amount, date/channel/merchant keys, and rule-feature flags. The risk score is hand-authored, not trained or calibrated.
- `DIM_DATE`, `DIM_CHANNEL`, and `DIM_MERCHANT` support calendar, channel, merchant/MCC, and merchant-location analysis. `DIM_USER` has bucketed customer attributes, but customer segmentation is not required for this report.
- Existing Tableau assets are `tableau/dashboards.twb` and three screenshots. Power BI Desktop is installed, but no Power BI report/project file is present.
- The retained `DATA_QUALITY_CHECKS` table and any stored run history must be inspected before deciding whether the data-quality page can truthfully show persisted pipeline freshness. Do not imply continuous monitoring: the pipeline is manually run.

## KPI dictionary (proposed)

All measures use the transaction fact's one-row-per-source-row grain. Eligible transactions are fact rows with `is_fraud` in `{0,1}`; null/non-binary labels are excluded from both numerator and denominator and their count is surfaced as a quality check.

| KPI | Definition |
|---|---|
| Eligible transactions | Count of fact rows whose fraud label is 0 or 1. |
| Confirmed fraud transactions | Count of eligible rows with `is_fraud = 1`. |
| Confirmed fraud rate | Confirmed fraud transactions / eligible transactions. |
| Transaction amount | Sum of `amount` for eligible transactions with a valid amount. |
| Confirmed fraud amount | Sum of `amount` for eligible rows with `is_fraud = 1` and a valid amount. |
| Fraud value rate | Confirmed fraud amount / transaction amount, using valid amount rows for both sums. |
| Average confirmed fraud amount | Confirmed fraud amount / confirmed fraud transactions with a valid amount. |
| High-risk transactions | Eligible rows where `risk_level = 'High Risk'`; a retrospective review-volume indicator, not a live queue. |
| High-risk volume share | High-risk transactions / eligible transactions. |
| High-risk fraud rate | Confirmed fraud transactions in High Risk / eligible High Risk transactions. |
| High-risk fraud capture | Confirmed fraud transactions in High Risk / all confirmed fraud transactions. |

Baseline reference values to reconcile: 24,386,900 transactions; 29,757 confirmed fraud rows; 0.1220% confirmed fraud rate; $1,064,098,117.16 total transaction amount; $3,231,338.63 confirmed fraud amount; $108.59 average confirmed fraud amount; 174,007 High Risk transactions; 1.9292% High Risk fraud rate; 11.28% of all confirmed fraud in High Risk. These are historical reference values, not hard-coded measures.

## Report design

1. **Executive Overview** — eligible transaction and fraud volumes, fraud rate and amount, fraud value rate, a time trend, and one concise business interpretation. Include the date range and a synthetic-data note.
2. **Risk and Fraud Patterns** — volume and fraud rate by risk tier, channel, MCC, hour, and supported merchant geography; high-risk volume, fraud rate, and fraud capture shown together. Use bar/line comparisons for rates, not pie/donut slices. Keep small-volume groups visible only with counts and a documented minimum-volume rule.
3. **Data Quality and Validation** — build/test status and verified source-to-model reconciliation, label/amount/null checks, and coverage notes. Show persisted load freshness/failure history only if the retained Snowflake metadata supports it; otherwise clearly label the page as a static validation snapshot and include the verification date.

Use accessible contrast and do not rely on color alone. Any geography view must disclose missing, online, non-US, and unknown locations; use the merchant location rather than implying customer residence.

## Semantic model and connectivity

- Build a star-shaped Power BI semantic model with one-to-many, single-direction relationships from dimensions to the fact using the dbt surrogate keys. Date filtering uses `DIM_DATE[date_key]` -> `FCT_TRANSACTIONS[date_key]`; mark the date table if supported by the saved Power BI format.
- Hide technical keys from report consumers. Use explicit DAX measures for each KPI; do not use implicit visual aggregations for business metrics.
- Evaluate Import and DirectQuery with representative report queries before selecting the final mode. Keep the evaluation to one manually run session on the existing X-Small warehouse; compare responsiveness and compute footprint, do not resize the warehouse, and do not enable scheduled refresh. Do not repeat a full-data evaluation without renewed owner approval. Keep connection identifiers in documented parameters/settings and authentication in the connector's secure sign-in flow.
- Preferred deliverable is a Power BI project format supported by the installed Desktop version, plus PNG screenshots for GitHub. If Power BI cannot save a source-friendly project format, use a PBIX and document that binary-review limitation.

## Approaches considered

1. **Keep Tableau and add a separate Power BI report.** Lowest risk to prior work, but leaves two active dashboard experiences and splits the portfolio story.
2. **Make Power BI primary and archive Tableau assets.** Selected by the owner because Phase 5 explicitly targets Power BI and the existing repository has a complete Tableau set. Keep the Tableau workbook/screenshots recoverable in an archive location and update the README so only Power BI is presented as the current dashboard. This avoids losing prior work while keeping the main experience focused.
3. **Replace Tableau and delete its files.** Fewest dashboard artifacts, but permanently removes prior portfolio work and is unnecessary to deliver Phase 5; not recommended without separate explicit authorization.

The owner selected the archive approach. The move itself remains part of implementation after design approval; no Tableau file has been moved or deleted yet.

## Acceptance criteria

- KPI dictionary includes formulas, eligibility rules, amounts, and high-risk capture; no denominator is implicit.
- Three Power BI pages are saved and documented with accessible titles, labels, definitions, and synthetic-data limitations.
- Every report KPI is checked against a corresponding independent Snowflake query and matches within defined numeric rounding.
- A documented Import/DirectQuery decision is based on observed performance and compute considerations from one manually run evaluation on the existing X-Small warehouse; there is no scheduled refresh or warehouse resize.
- The data-quality page's claims match persisted evidence; if no ingestion-run history exists, it is labeled a point-in-time validation snapshot.
- Existing Tableau assets are preserved in an archive only after design approval; no deletion or GitHub publication occurs as part of this design review.
- README and dashboard guide explain setup, Snowflake connector configuration without secrets, KPI meanings, screenshots, limitations, and refresh behavior.