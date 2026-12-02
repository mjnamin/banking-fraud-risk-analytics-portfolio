-- Run after dbt build and before final_cleanup.sql.
-- Returns one row per comparison. All mismatches must equal zero before dropping bridges.
WITH transaction_counts AS (
    SELECT 'transactions' AS source_name,
           (SELECT COUNT(*) FROM BANKING_ANALYTICS.ANALYTICS.TRANSACTIONS_CLEAN) AS bridge_rows,
           (SELECT COUNT(*) FROM BANKING_ANALYTICS.ANALYTICS.STG_TRANSACTIONS) AS dbt_rows
), user_counts AS (
    SELECT 'users' AS source_name,
           (SELECT COUNT(*) FROM BANKING_ANALYTICS.ANALYTICS.USERS_CLEAN) AS bridge_rows,
           (SELECT COUNT(*) FROM BANKING_ANALYTICS.ANALYTICS.STG_USERS) AS dbt_rows
), transaction_differences AS (
    SELECT COUNT(*) AS mismatched_rows
    FROM BANKING_ANALYTICS.ANALYTICS.TRANSACTIONS_CLEAN b
    FULL OUTER JOIN BANKING_ANALYTICS.ANALYTICS.STG_TRANSACTIONS d
      ON b.transaction_id = d.transaction_id
    WHERE b.transaction_id IS NULL OR d.transaction_id IS NULL
       OR b.source_file IS DISTINCT FROM d.source_file
       OR b.source_file_row_number IS DISTINCT FROM d.source_file_row_number
       OR b.user_id IS DISTINCT FROM d.user_id
       OR b.card_id IS DISTINCT FROM d.card_id
       OR b.transaction_datetime IS DISTINCT FROM d.transaction_timestamp
       OR b.transaction_date IS DISTINCT FROM d.transaction_date
       OR b.transaction_hour IS DISTINCT FROM d.transaction_hour
       OR b.transaction_day_name IS DISTINCT FROM d.transaction_day_name
       OR b.transaction_month IS DISTINCT FROM d.transaction_month
       OR b.amount IS DISTINCT FROM d.amount
       OR upper(b.transaction_channel) IS DISTINCT FROM d.transaction_channel
       OR b.merchant_id IS DISTINCT FROM d.merchant_id
       OR b.merchant_city IS DISTINCT FROM d.merchant_city
       OR upper(b.merchant_state) IS DISTINCT FROM d.merchant_state
       OR b.merchant_zip IS DISTINCT FROM d.merchant_zip
       OR b.mcc IS DISTINCT FROM d.mcc
       OR b.error_type IS DISTINCT FROM d.error_type
       OR b.error_flag IS DISTINCT FROM d.error_flag
       OR b.is_fraud IS DISTINCT FROM d.is_fraud
), user_differences AS (
    SELECT COUNT(*) AS mismatched_rows
    FROM BANKING_ANALYTICS.ANALYTICS.USERS_CLEAN b
    FULL OUTER JOIN BANKING_ANALYTICS.ANALYTICS.STG_USERS d
      ON b.user_id = d.user_id
    WHERE b.user_id IS NULL OR d.user_id IS NULL
       OR b.source_file IS DISTINCT FROM d.source_file
       OR b.source_file_row_number IS DISTINCT FROM d.source_file_row_number
       OR b.current_age IS DISTINCT FROM d.current_age
       OR b.gender IS DISTINCT FROM d.gender
       OR b.city IS DISTINCT FROM d.city
       OR upper(b.state) IS DISTINCT FROM d.state
       OR b.yearly_income_person IS DISTINCT FROM d.yearly_income
       OR b.total_debt IS DISTINCT FROM d.total_debt
       OR b.fico_score IS DISTINCT FROM d.fico_score
       OR b.num_credit_cards IS DISTINCT FROM d.num_credit_cards
       OR b.age_group IS DISTINCT FROM d.age_group
       OR b.fico_band IS DISTINCT FROM d.fico_band
       OR b.debt_to_income_ratio IS DISTINCT FROM d.debt_to_income_ratio
)
SELECT 'transactions' AS comparison, bridge_rows, dbt_rows,
       (SELECT mismatched_rows FROM transaction_differences) AS mismatched_rows
FROM transaction_counts
UNION ALL
SELECT 'users', bridge_rows, dbt_rows,
       (SELECT mismatched_rows FROM user_differences)
FROM user_counts;
