-- Monthly Fraud Summary
DROP TABLE IF EXISTS fraud_monthly_summary;

CREATE TABLE fraud_monthly_summary AS
SELECT
    DATE_TRUNC('month', transaction_datetime)::DATE AS transaction_month,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount,
    ROUND(AVG(CASE WHEN is_fraud = 1 THEN amount END), 2) AS avg_fraud_amount
FROM fraud_transactions_model_ready
GROUP BY DATE_TRUNC('month', transaction_datetime)::DATE
ORDER BY transaction_month;


-- Channel Summary
DROP TABLE IF EXISTS fraud_channel_summary;

CREATE TABLE fraud_channel_summary AS
SELECT
    transaction_channel,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount
FROM fraud_transactions_model_ready
GROUP BY transaction_channel;


-- MCC Summary
DROP TABLE IF EXISTS fraud_mcc_summary;

CREATE TABLE fraud_mcc_summary AS
SELECT
    mcc,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount
FROM fraud_transactions_model_ready
GROUP BY mcc
HAVING COUNT(*) >= 100;


-- Hour Summary
DROP TABLE IF EXISTS fraud_hour_summary;

CREATE TABLE fraud_hour_summary AS
SELECT
    transaction_hour,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount
FROM fraud_transactions_model_ready
GROUP BY transaction_hour
ORDER BY transaction_hour;


-- FICO Band Summary
DROP TABLE IF EXISTS fraud_fico_summary;

CREATE TABLE fraud_fico_summary AS
SELECT
    fico_band,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(AVG(amount), 2) AS avg_transaction_amount,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount
FROM fraud_transactions_model_ready
GROUP BY fico_band;


-- Risk Level Summary
DROP TABLE IF EXISTS fraud_risk_level_summary;

CREATE TABLE fraud_risk_level_summary AS
SELECT
    risk_level,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount
FROM fraud_transactions_model_ready
GROUP BY risk_level;


-- Merchant State Summary
DROP TABLE IF EXISTS fraud_merchant_state_summary;

CREATE TABLE fraud_merchant_state_summary AS
SELECT
    merchant_state,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount
FROM fraud_transactions_model_ready
WHERE merchant_state IS NOT NULL
GROUP BY merchant_state
HAVING COUNT(*) >= 100;

-- High Risk Transaction Review Top 10,000
DROP TABLE IF EXISTS high_risk_transaction_review_top_10000;

CREATE TABLE high_risk_transaction_review_top_10000 AS
SELECT
    transaction_datetime,
    user_id,
    card_id,
    amount,
    transaction_channel,
    merchant_id,
    merchant_city,
    merchant_state,
    mcc,
    error_type,
    current_age,
    gender,
    fico_score,
    fico_band,
    debt_to_income_ratio,
    risk_score,
    risk_level,
    is_fraud
FROM fraud_transactions_model_ready
WHERE risk_level = 'High Risk'
ORDER BY risk_score DESC, amount DESC
LIMIT 10000;

CREATE INDEX IF NOT EXISTS idx_high_risk_review_is_fraud
ON high_risk_transaction_review_top_10000(is_fraud);

CREATE INDEX IF NOT EXISTS idx_high_risk_review_mcc
ON high_risk_transaction_review_top_10000(mcc);

CREATE INDEX IF NOT EXISTS idx_high_risk_review_risk_score
ON high_risk_transaction_review_top_10000(risk_score);

ANALYZE high_risk_transaction_review_top_10000;