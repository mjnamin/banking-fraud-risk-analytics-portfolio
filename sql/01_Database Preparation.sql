CREATE TABLE fraud_transactions_model_ready (
    transaction_id INT PRIMARY KEY,
    user_id INT,
    card_id INT,
    transaction_datetime TIMESTAMP,
    transaction_date DATE,
    transaction_hour INT,
    transaction_day_name VARCHAR(20),
    transaction_month VARCHAR(10),
    amount NUMERIC(12,2),
    transaction_channel VARCHAR(50),
    merchant_id BIGINT,
    merchant_city VARCHAR(100),
    merchant_state VARCHAR(20),
    merchant_zip VARCHAR(20),
    mcc INT,
    error_type VARCHAR(100),
    error_flag INT,
    is_fraud INT,
    current_age INT,
    retirement_age INT,
    birth_year INT,
    birth_month INT,
    gender VARCHAR(20),
    city VARCHAR(100),
    state VARCHAR(20),
    zipcode VARCHAR(20),
    per_capita_income_zipcode NUMERIC(12,2),
    yearly_income_person NUMERIC(12,2),
    total_debt NUMERIC(12,2),
    fico_score INT,
    num_credit_cards INT,
    age_group VARCHAR(20),
    fico_band VARCHAR(20),
    debt_to_income_ratio NUMERIC(12,4),
    out_of_state_flag INT,
    online_transaction_flag INT,
    late_night_flag INT,
    high_amount_flag INT,
    high_risk_mcc_flag INT,
    risk_score INT,
    risk_level VARCHAR(20)
);

CREATE INDEX IF NOT EXISTS idx_model_ready_transaction_datetime
ON fraud_transactions_model_ready(transaction_datetime);

CREATE INDEX IF NOT EXISTS idx_model_ready_is_fraud
ON fraud_transactions_model_ready(is_fraud);

CREATE INDEX IF NOT EXISTS idx_model_ready_mcc
ON fraud_transactions_model_ready(mcc);

CREATE INDEX IF NOT EXISTS idx_model_ready_transaction_channel
ON fraud_transactions_model_ready(transaction_channel);

CREATE INDEX IF NOT EXISTS idx_model_ready_amount
ON fraud_transactions_model_ready(amount);

CREATE INDEX IF NOT EXISTS idx_model_ready_user_id
ON fraud_transactions_model_ready(user_id);

CREATE INDEX IF NOT EXISTS idx_model_ready_transaction_hour
ON fraud_transactions_model_ready(transaction_hour);

CREATE INDEX IF NOT EXISTS idx_model_ready_fico_band
ON fraud_transactions_model_ready(fico_band);

VACUUM ANALYZE fraud_transactions_model_ready;

