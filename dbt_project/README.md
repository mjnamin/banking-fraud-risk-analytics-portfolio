# Banking Fraud Analytics dbt project

This dbt project builds an analysis-ready star schema in Snowflake for the synthetic IBM credit-card transactions portfolio.

## Model lineage

```mermaid
flowchart LR
  TC[(RAW.TRANSACTIONS_EXTERNAL)] --> ST[stg_transactions]
  UC[(RAW.USERS_EXTERNAL)] --> SU[stg_users]
  ST --> I[int_transactions_enriched]
  SU --> I
  I --> F[fct_transactions]
  ST --> DD[dim_date]
  ST --> DT[dim_time]
  ST --> DC[dim_channel]
  ST --> DM[dim_merchant]
  ML[mcc_lookup] --> DM
  SU --> DU[dim_user]
  DD --> F
  DT --> F
  DC --> F
  DM --> F
  DU --> F
```

## Why these sources

Snowflake external tables point to the original CSVs in the S3 landing zone. dbt reads those files directly; it does not reload them into native raw or clean tables. The file row number creates stable keys: transaction ID equals the transaction file row number, while user ID equals the profile file row number minus one. This preserves the existing transaction-to-profile join.

All type casting, normalization, date attributes, channel and error standardization, age and FICO bands, and debt-to-income calculation live in the dbt staging models. Profile name, address, apartment, exact coordinates, and other unnecessary identifying fields are not selected into dbt models.
## Models

| Layer | Models | Materialization | Purpose |
|---|---|---|---|
| Staging | `stg_transactions`, `stg_users` | Views | Safe casts, standardization, and deterministic de-duplication by source key |
| Intermediate | `int_transactions_enriched` | View | Profile join, fraud indicators, p95 amount threshold, and transparent risk rules |
| Marts | `dim_date`, `dim_time`, `dim_channel`, `dim_merchant`, `dim_user`, `mcc_lookup`, `fct_transactions` | Tables | Star schema with calendar, hour-of-day, merchant category, and channel dimensions |
| Reporting aggregates | `agg_fraud_monthly`, `agg_time_patterns`, `agg_merchant_performance`, `agg_risk_score_performance` | Tables | Dashboard-ready additive counts and amounts at documented visual grains |
| Validation | `agg_data_quality_summary` | Table | Point-in-time reconciliation, parsing, profile-match, and merchant-location coverage summary |

The fact grain is one row per source transaction. The risk score follows the project's existing point weights and is not a fraud probability. The approximate 95th percentile keeps the amount threshold practical at full scale. No incremental model is used: this dataset is a static historical snapshot with no update watermark or late-arriving change contract. Negative amounts are preserved; they can represent credits or reversals and are not automatically rejected.

The customer dimension uses bucketed age, FICO, income, debt-to-income, and card-count attributes. It omits customer name, address, apartment, exact ZIP, gender, exact income, and exact debt. The fraud label appears in the fact table for retrospective evaluation only.

`DIM_TIME` maps hours 0–23 to a readable hour and daypart. `DIM_MERCHANT` labels MCCs using the maintained public Visa manual mapping. MCCs not covered by the curated mapping remain visible with an `MCC <code> (description unavailable)` label and an `UNMAPPED` source status. Merchant location is classified from the merchant state field as `US_STATE`, `NON_US_OR_UNMAPPED`, or `UNKNOWN`; the transaction channel remains a separate field, so missing location is never treated as online.

Staging flags separate missing amount/date/fraud/MCC/user ID values from values that are present but cannot be parsed. `AGG_DATA_QUALITY_SUMMARY` is a point-in-time snapshot refreshed with the dbt model build; it is not a stored run-history or test-status table. Power BI should calculate rates as a ratio of summed eligible counts or amounts, not as an average of precomputed group rates.

## Score and KPI definitions

| Measure | Definition |
|---|---|
| Transaction count | `COUNT(transaction_id)` |
| Confirmed fraud transactions | `SUM(is_fraud)` where the source label is 1 |
| Fraud rate | Confirmed fraud transactions / transaction count |
| Fraud amount | Sum of `amount` where `is_fraud = 1` |
| High-risk transactions | Count where `risk_level = 'High Risk'` |

The score weights are: high amount (at or above approximate 95th percentile) 30; late-night (00:00–05:59) 20; online channel 20; selected high-risk MCC 20; transaction error 10; customer home state differs from merchant state 10. Tiers are Low Risk below 30, Medium Risk from 30 to 59, and High Risk from 60 onward. These rules are a prioritization heuristic, not a probability or an automatic action.

## Setup

Use Python 3.11–3.13 and create a virtual environment from this folder:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item profiles.yml.example profiles.yml
Copy-Item .env.example .env
```

Fill in `.env` with the Snowflake account identifier, username, and a least-privilege role. `profiles.yml` uses Snowflake SSO through `externalbrowser`; it does not store a password. Keep the populated `.env` and `profiles.yml` local; both are ignored by git.

PowerShell does not load `.env` automatically. In each new terminal, load its values into that terminal's process environment and set the profile directory to this project:

```powershell
Get-Content .env | Where-Object { $_ -match '^[A-Z_][A-Z0-9_]*=' } | ForEach-Object {
    $name, $value = $_ -split '=', 2
    Set-Item -Path "Env:$name" -Value $value
}
$env:DBT_PROFILES_DIR = (Get-Location).Path
```

The Snowflake role needs `USAGE` on the `BANKING_INGEST_WH` warehouse, the `BANKING_ANALYTICS` database, and the `RAW` and `ANALYTICS` schemas; `SELECT` on `RAW.TRANSACTIONS_EXTERNAL` and `RAW.USERS_EXTERNAL`; and `CREATE TABLE` and `CREATE VIEW` on `ANALYTICS`. It does not need access to the original source PII columns in `USERS_EXTERNAL` beyond the selected staging fields. Grant only the required object privileges to the role used in `SNOWFLAKE_ROLE` and its parent database/schema privileges.

## Run

From this folder, after the account and role values are set:

```powershell
dbt debug --connection --profiles-dir .
dbt build --profiles-dir .
dbt docs generate --profiles-dir .
```

`dbt build --profiles-dir .` runs the models and tests in dependency order. Review the reconciliation test results before using the marts in Power BI. `target/` contains the generated manifest, catalog, and documentation artifacts and is excluded from git.

### Offline pull-request validation

The repository's `.github/workflows/validate.yml` runs Python lint/tests and `dbt parse --no-partial-parse` on pull requests. It copies `profiles.yml.example` into a temporary directory and supplies placeholder Snowflake environment values. Parsing checks project syntax and dependencies without opening a Snowflake connection; it does not prove model SQL or data tests pass. Full `dbt build` and reconciliation are separate, manually triggered operations documented in [the operations runbook](../docs/operations-runbook.md). The dbt generic tests use the `arguments:` format required by the pinned dbt 2.0 CLI.

## Tests and limitations

- Key columns are tested for nulls and duplicates; dimensions are tested for unique keys; fact foreign keys are tested with relationships.
- Fraud labels, risk levels, and binary flags use accepted-value tests.
- A reconciliation test compares fact transaction count, total amount, fraud count, and fraud amount to `stg_transactions`.
- A rule-consistency test verifies the published risk score against its six documented indicator flags.
- The dataset is synthetic and static. Results demonstrate portfolio engineering and must not be used for actual fraud decisions.




## Snowflake source and cleanup scripts

Run `scripts/create_external_sources.sql` once after the S3 stage and file format exist. It registers only the two CSV paths with directory-level patterns; it does not copy data. The deployed dbt project completed `dbt build` successfully: all 8 models and 39 tests passed. Before cleanup, `scripts/validate_external_parity.sql` confirmed full-data parity with 24,386,900 transactions, 2,000 users, and zero value mismatches. That one-time parity script depends on the bridge tables and cannot be rerun after cleanup unless those comparison tables are recreated. After the full parity check passed, the four native raw/clean bridge tables were removed with `scripts/final_cleanup.sql`. The S3 files, stage, external tables, and `DATA_QUALITY_CHECKS` table were retained.
