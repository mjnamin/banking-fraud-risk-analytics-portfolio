-- Overall Fraud Summary
SELECT
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / NULLIF(COUNT(*), 0), 2) AS confirmed_fraud_rate_percent,
    SUM(error_flag) AS transactions_with_errors,
    ROUND(SUM(error_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS error_rate_percent,
    ROUND(AVG(amount), 2) AS avg_transaction_amount,
    ROUND(SUM(amount), 2) AS total_transaction_amount,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS total_fraud_amount,
    ROUND(AVG(CASE WHEN is_fraud = 1 THEN amount END), 2) AS avg_fraud_amount
FROM fraud_transactions_model_ready;

-- Fraud by Transaction Channel
SELECT
    transaction_channel,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount,
    ROUND(AVG(risk_score), 2) AS avg_risk_score,
    SUM(error_flag) AS error_count,
    ROUND(SUM(error_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS error_rate_percent
FROM fraud_transactions_model_ready
GROUP BY transaction_channel
ORDER BY fraud_rate_percent DESC;

-- Fraud by MCC
SELECT
    mcc,
    COUNT(*) AS total_transactions,
    ROUND(SUM(amount), 2) AS total_amount,
    ROUND(AVG(amount), 2) AS avg_amount,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    SUM(error_flag) AS error_count,
    SUM(high_risk_mcc_flag) AS high_risk_mcc_count,
    SUM(is_fraud) AS confirmed_fraud_count,
    ROUND(AVG(risk_score), 2) AS avg_risk_score
FROM fraud_transactions_model_ready
GROUP BY mcc
ORDER BY avg_risk_score DESC, total_transactions DESC;

-- Fraud by Transaction Hour
SELECT
    transaction_hour,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount
FROM fraud_transactions_model_ready
GROUP BY transaction_hour
ORDER BY transaction_hour;

-- Fraud by FICO Band
SELECT
    fico_band,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(AVG(amount), 2) AS avg_transaction_amount
FROM fraud_transactions_model_ready
GROUP BY fico_band
ORDER BY fraud_rate_percent DESC;


-- Fraud by Merchant State
SELECT
    merchant_state,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount
FROM fraud_transactions_model_ready
WHERE merchant_state IS NOT NULL
GROUP BY merchant_state
HAVING COUNT(*) >= 100
ORDER BY fraud_amount DESC
LIMIT 20;


-- Validate the Risk Score Against Confirmed Fraud
SELECT
    risk_level,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_percent,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount
FROM fraud_transactions_model_ready
GROUP BY risk_level
ORDER BY fraud_rate_percent DESC;

-- Distribution of Transactions by Risk Level
SELECT
    risk_level,
    COUNT(*) AS total_transactions,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS transaction_share_percent
FROM fraud_transactions_model_ready
GROUP BY risk_level
ORDER BY transaction_share_percent DESC;