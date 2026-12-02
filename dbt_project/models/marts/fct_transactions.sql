with enriched as (
    select * from {{ ref('int_transactions_enriched') }}
)
select
    e.transaction_id,
    to_number(to_char(e.transaction_date, 'YYYYMMDD'))::number(8, 0) as date_key,
    e.transaction_hour::number(2, 0) as hour_key,
    md5(upper(coalesce(e.transaction_channel, 'UNKNOWN'))) as channel_key,
    md5(to_json(array_construct(
        e.merchant_id, e.merchant_city, e.merchant_state, e.merchant_zip, e.mcc
    ))) as merchant_key,
    e.user_id,
    e.transaction_timestamp,
    e.transaction_date,
    e.amount,
    e.is_fraud,
    e.error_flag,
    e.out_of_state_flag,
    e.online_transaction_flag,
    e.late_night_flag,
    e.high_amount_flag,
    e.high_risk_mcc_flag,
    e.user_profile_matched_flag,
    e.user_id_missing_flag,
    e.user_id_parse_failure_flag,
    e.amount_missing_flag,
    e.amount_parse_failure_flag,
    e.transaction_timestamp_missing_flag,
    e.transaction_timestamp_parse_failure_flag,
    e.fraud_label_missing_flag,
    e.fraud_label_invalid_flag,
    e.mcc_missing_flag,
    e.mcc_parse_failure_flag,
    e.amount_p95,
    e.risk_score,
    e.risk_level
from enriched e
