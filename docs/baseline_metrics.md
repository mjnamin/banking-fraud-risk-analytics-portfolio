# Baseline Metrics

## Audit scope

Read-only source audit on 2026-11-25. The full raw transaction CSV was streamed for counts, totals, dates, and nulls; the profile file was counted. No source data was changed and the notebook was not rerun.

## Source and row baseline

- Source: IBM synthetic credit-card transactions, published through Kaggle's Credit Card Transactions dataset (linked from the README).
- Raw source objects are in the project S3 landing zone; CSV files are intentionally excluded from this public repository.
- Transaction columns: User, Card, Year, Month, Day, Time, Amount, Use Chip, Merchant Name, Merchant City, Merchant State, Zip, MCC, Errors?, Is Fraud?.
- Transaction rows: 24,386,900.
- Profile rows: 2,000.
- Distinct transaction users: 2,000, IDs 0-1999; profile row count is 2,000 and notebook assigns profile row index as user_id.
- Distinct source card values: 9.
- Date coverage: 1991-01-02 through 2020-02-28, across 10,599 distinct dates.
- Fraud label: Is Fraud?; Yes = confirmed fraud, No = not labeled fraud in the synthetic dataset.

## Independently scanned metrics

| Measure | Value |
|---|---:|
| Total transactions | 24,386,900 |
| Confirmed fraud rows | 29,757 |
| Non-fraud-label rows | 24,357,143 |
| Fraud rate | 0.1220% |
| Sum of transaction amounts | $1,064,098,117.16 |
| Sum of amounts labeled fraud | $3,231,338.63 |
| Average fraud amount | $108.59 |
| Amount parse failures | 0 |

Fraud count and fraud amount match the README and final report.

## Raw source nulls

| Field | Null rows | Null rate |
|---|---:|---:|
| Errors? | 23,998,469 | 98.41% |
| Merchant State | 2,720,821 | 11.16% |
| Zip | 2,878,135 | 11.81% |

The notebook maps missing Errors? to None. Missing location fields should remain explicitly classified (for example, online or unknown) unless a documented source rule supports a stronger interpretation.

## Independently verified derived baseline

The raw source and the existing 6.1 GB model-ready CSV were scanned. This verifies the saved output, not a fresh notebook rerun. The tier counts and totals match the README/report.

| Risk tier | Transactions | Confirmed fraud | Fraud rate | Fraud amount |
|---|---:|---:|---:|---:|
| Low Risk | 22,157,347 | 13,382 | 0.0604% | $452,561.98 |
| Medium Risk | 2,055,546 | 13,018 | 0.6333% | $1,947,070.30 |
| High Risk | 174,007 | 3,357 | 1.9292% | $831,706.35 |

High Risk covers 0.71% of transactions and 11.28% of confirmed fraud. The 31.9x high-to-low rate ratio is a lift comparison; it does not mean that the High Risk tier captures most fraud.

The model-ready output has scores from 0 to 100, no null risk levels, and sequential transaction_id values from 1 through 24,386,900. The current data therefore has no score overflow, but the scoring rules can theoretically sum to 110 and remain unsafe for other inputs. Sequential generated IDs are unique, but do not establish whether two source rows describe the same transaction.

## Findings and limitations

1. The raw source has no transaction ID. The notebook creates transaction_id from row order (1..N), so it is not stable if rows are reordered or ingested incrementally. Preserve a source key if available; otherwise document and validate a deterministic composite key.
2. Exact duplicate transaction counts are not established because no source key or duplicate definition exists. Define a candidate key before deduplication; do not silently remove rows.
3. The notebook assigns user IDs from profile row positions. The observed transaction user domain is 0-1999 with 2,000 profiles, but validate join uniqueness and unmatched rows explicitly.
4. Score weights sum to 110 (30+20+20+20+10+10), while the risk-tier bin ends at 100. The existing output has max score 100 and zero null risk tiers, but the rule weights can theoretically reach 110. Resolve the scale or overflow tier so future data cannot produce unclassified rows.
5. Timestamp parsing uses errors=coerce and amount conversion has no reject report. Add invalid-row counts and reconciliation checks before publishing KPIs.
6. The public GitHub repository contains 1,000-row transaction samples and profile files, not the full transaction files. The full raw and processed files remain local and the published .gitignore excludes them.
7. The GitHub About description says 2.5M transactions while the README and audited source say 24.4M; align the short description.
8. Database totals, unique transaction keys, duplicates, and full pipeline reproduction remain to be validated from a usable local checkout/database.



