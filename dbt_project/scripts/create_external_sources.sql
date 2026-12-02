-- Register the S3 files with external tables. The stage and file format are
-- created by ../banking_analytics_setup.sql. No data is copied into Snowflake.
-- The PATTERN filters the stage directory to one exact CSV per table.
CREATE OR REPLACE EXTERNAL TABLE BANKING_ANALYTICS.RAW.TRANSACTIONS_EXTERNAL (
    user_id VARCHAR AS (VALUE:c1::VARCHAR),
    card_id VARCHAR AS (VALUE:c2::VARCHAR),
    year VARCHAR AS (VALUE:c3::VARCHAR),
    month VARCHAR AS (VALUE:c4::VARCHAR),
    day VARCHAR AS (VALUE:c5::VARCHAR),
    time VARCHAR AS (VALUE:c6::VARCHAR),
    amount VARCHAR AS (VALUE:c7::VARCHAR),
    use_chip VARCHAR AS (VALUE:c8::VARCHAR),
    merchant_name VARCHAR AS (VALUE:c9::VARCHAR),
    merchant_city VARCHAR AS (VALUE:c10::VARCHAR),
    merchant_state VARCHAR AS (VALUE:c11::VARCHAR),
    zip VARCHAR AS (VALUE:c12::VARCHAR),
    mcc VARCHAR AS (VALUE:c13::VARCHAR),
    errors VARCHAR AS (VALUE:c14::VARCHAR),
    is_fraud VARCHAR AS (VALUE:c15::VARCHAR)
)
LOCATION = @BANKING_ANALYTICS.RAW.IBM_CREDIT_CARD_TRANSACTIONS_STAGE
FILE_FORMAT = (FORMAT_NAME = 'BANKING_ANALYTICS.RAW.BANKING_CSV_FF')
PATTERN = '.*transactions_raw[.]csv'
AUTO_REFRESH = FALSE;

CREATE OR REPLACE EXTERNAL TABLE BANKING_ANALYTICS.RAW.USERS_EXTERNAL (
    person VARCHAR AS (VALUE:c1::VARCHAR),
    current_age VARCHAR AS (VALUE:c2::VARCHAR),
    retirement_age VARCHAR AS (VALUE:c3::VARCHAR),
    birth_year VARCHAR AS (VALUE:c4::VARCHAR),
    birth_month VARCHAR AS (VALUE:c5::VARCHAR),
    gender VARCHAR AS (VALUE:c6::VARCHAR),
    address VARCHAR AS (VALUE:c7::VARCHAR),
    apartment VARCHAR AS (VALUE:c8::VARCHAR),
    city VARCHAR AS (VALUE:c9::VARCHAR),
    state VARCHAR AS (VALUE:c10::VARCHAR),
    zipcode VARCHAR AS (VALUE:c11::VARCHAR),
    latitude VARCHAR AS (VALUE:c12::VARCHAR),
    longitude VARCHAR AS (VALUE:c13::VARCHAR),
    per_capita_income_zipcode VARCHAR AS (VALUE:c14::VARCHAR),
    yearly_income_person VARCHAR AS (VALUE:c15::VARCHAR),
    total_debt VARCHAR AS (VALUE:c16::VARCHAR),
    fico_score VARCHAR AS (VALUE:c17::VARCHAR),
    num_credit_cards VARCHAR AS (VALUE:c18::VARCHAR)
)
LOCATION = @BANKING_ANALYTICS.RAW.IBM_CREDIT_CARD_TRANSACTIONS_STAGE
FILE_FORMAT = (FORMAT_NAME = 'BANKING_ANALYTICS.RAW.BANKING_CSV_FF')
PATTERN = '.*users_raw[.]csv'
AUTO_REFRESH = FALSE;
