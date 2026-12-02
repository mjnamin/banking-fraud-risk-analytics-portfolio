-- Run only after validate_external_parity.sql returns zero row-count and value mismatches
-- and dbt build passes. Original S3 source files and external tables remain intact.
DROP TABLE IF EXISTS BANKING_ANALYTICS.ANALYTICS.TRANSACTIONS_CLEAN;
DROP TABLE IF EXISTS BANKING_ANALYTICS.ANALYTICS.USERS_CLEAN;
DROP TABLE IF EXISTS BANKING_ANALYTICS.RAW.TRANSACTIONS_RAW;
DROP TABLE IF EXISTS BANKING_ANALYTICS.RAW.USERS_RAW;
