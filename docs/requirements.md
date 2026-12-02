# Requirements and Current-State Specification

## Status and evidence

Initial Phase 0 specification based on the current README, notebooks, PostgreSQL scripts, Tableau workbook/screenshots, final report, and raw-data scan. Items marked Assumption are inferred from the existing portfolio and need owner confirmation.

## Business problem

Demonstrate an explainable workflow that finds patterns associated with fraud labels in synthetic transaction data and prioritizes historical transactions for human review. This is a portfolio demonstration, not a production bank system or fraud-probability model.

## Stakeholders and decisions

- Assumption: primary users are fraud operations analysts reviewing a queue and fraud-risk managers monitoring aggregate patterns.
- Decisions supported: which historical transactions to review first; which channels, merchant categories, and times merit investigation; whether review volume is manageable.
- The score must not be presented as an automatic approval/decline rule or calibrated probability.

## Analytical questions

1. What are transaction volume, confirmed fraud count/rate, and confirmed fraud amount overall?
2. How do rates and amounts differ by channel, hour, month, MCC, risk tier, and geography where the source supports comparison?
3. What share of transactions and confirmed fraud does each risk tier capture, and what review volume would it create?
4. Which data-quality issues affect denominators or interpretation of geography and customer-profile views?

## KPI definitions

- Eligible transactions: valid transaction rows with a non-null binary fraud label. Current SQL assumes every row is eligible; exclusions must be explicit.
- Transaction count: count of eligible transaction rows.
- Confirmed fraud count: eligible rows where source label is Yes / is_fraud = 1.
- Confirmed fraud rate: confirmed fraud count divided by eligible transaction count.
- Confirmed fraud amount: sum of amount for rows labeled fraud.
- Average confirmed fraud amount: fraud amount divided by confirmed fraud count.
- High-risk volume/share: count in High Risk and that count divided by eligible transaction count.
- High-risk fraud rate: confirmed fraud rows in High Risk divided by eligible High Risk rows.
- Fraud capture rate: confirmed fraud rows in a selected tier/queue divided by all confirmed fraud rows. The saved output has 3,357 confirmed fraud rows among 174,007 High Risk transactions (1.9292% rate), capturing 11.28% of all confirmed fraud. Show this alongside queue volume before making operational-performance claims.
- Present rates with volume and fraud amount. Disclose minimum-volume rules for small MCC/geography groups.

## Data and provenance

- IBM synthetic credit-card transaction data published through Kaggle; the README links to the dataset page.
- Source contains 24,386,900 transaction rows and 2,000 profile rows.
- Source has no transaction ID; the notebook creates a row-number ID.
- Exact dataset release/version, retrieval date, source license, and checksum are not recorded in the README.
- GitHub contains first-1,000-row transaction samples with no fraud; they support schema inspection, not KPI reproduction or score evaluation.
- Preserve source types and missing values until conversion rules are documented. Separate expected missing values from malformed data.

## Current architecture

CSV source -> Python/pandas cleaning and feature engineering -> PostgreSQL model-ready table and summary tables -> Tableau dashboards.

SQL objects: fraud_transactions_model_ready, fraud_monthly_summary, fraud_channel_summary, fraud_mcc_summary, fraud_hour_summary, fraud_fico_summary, fraud_risk_level_summary, fraud_merchant_state_summary, and high_risk_transaction_review_top_10000.

## Known limitations and risks

- Synthetic source does not establish real-bank performance.
- Fraud prevalence is about 0.12%; report denominators and volumes alongside rates.
- First-1,000 transaction samples contain no fraud and cannot reproduce headline KPIs.
- The score is a hand-authored heuristic, not a probability or trained model.
- Score weights total 110 while current tier bins stop at 100. The scanned current output maxes at 100 with zero null tiers, but other data can overflow; resolve this before reuse.
- Age, gender, FICO, income, and debt require a clear business need and fairness review. The screenshot tooltip exposes the historical fraud label; keep outcomes in a separate evaluation view and remove the label from the analyst queue.
- Tableau fraud-rate donuts use slices for rates, implying parts of a whole. Use bars to compare channel/tier rates; reserve donuts for shares summing to a whole.
- Merchant State contains missing and non-US values. A US-only map must show its coverage and report international, online, and unknown locations separately.
- No database reconciliation or full pipeline rerun was performed during this audit.

## Phase 0 acceptance criteria

- Record row counts, amount totals, label counts, date coverage, and source nulls with a reproducible method.
- Document source key and duplicate definition; do not apply unverified deduplication.
- Inventory and preserve existing SQL, notebook, Tableau and report assets.
- Reproduce baseline metrics locally or explain differences.
- Document stakeholder assumptions, questions, KPI denominators, architecture, limitations, and acceptance criteria.
- Use a valid Git checkout before implementation; the inspected .git directory had no HEAD or config and Git status/log could not be read.

## Suggested priorities for later accepted phases

1. Validate stable keys, join cardinality, nulls, label values, date parsing, amount parsing, and row/amount reconciliation.
2. Correct score maximum/tier boundaries; add reason codes, threshold analysis, alert volume, precision, fraud capture, and false-positive measures.
3. Separate evaluation labels from the analyst queue and remove profile attributes not needed for review.
4. Use bar charts for rates, add MCC descriptions, clarify map coverage, and align the public short description to 24.4M.
5. Add run manifests and source version metadata so the analysis can be reproduced without publishing the full dataset.

## Current PostgreSQL table schema (from DDL)

The main table is fraud_transactions_model_ready. Its declared primary key is transaction_id INT, which the notebook creates from row order. No foreign keys, NOT NULL constraints, or CHECK constraints are declared.

Column types:
- INT: transaction_id, user_id, card_id, transaction_hour, mcc, error_flag, is_fraud, current_age, retirement_age, birth_year, birth_month, fico_score, num_credit_cards, out_of_state_flag, online_transaction_flag, late_night_flag, high_amount_flag, high_risk_mcc_flag, risk_score.
- BIGINT: merchant_id.
- TIMESTAMP: transaction_datetime.
- DATE: transaction_date.
- NUMERIC(12,2): amount, per_capita_income_zipcode, yearly_income_person, total_debt.
- NUMERIC(12,4): debt_to_income_ratio.
- VARCHAR: transaction_day_name VARCHAR(20), transaction_month VARCHAR(10), transaction_channel VARCHAR(50), merchant_city VARCHAR(100), merchant_state VARCHAR(20), merchant_zip VARCHAR(20), error_type VARCHAR(100), gender VARCHAR(20), city VARCHAR(100), state VARCHAR(20), zipcode VARCHAR(20), age_group VARCHAR(20), fico_band VARCHAR(20), risk_level VARCHAR(20).

The DDL creates indexes on transaction_datetime, is_fraud, mcc, transaction_channel, amount, user_id, transaction_hour, and fico_band, then runs VACUUM ANALYZE. Query-plan and index-size benefits have not been benchmarked.

