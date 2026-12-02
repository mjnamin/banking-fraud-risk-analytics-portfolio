with source_quality as (
    select
        count(*)::number(38, 0) as source_transaction_count,
        sum(amount)::number(38, 2) as source_transaction_amount,
        sum(is_fraud)::number(38, 0) as source_confirmed_fraud_count,
        sum(iff(is_fraud = 1 and amount is not null, amount, 0))::number(38, 2) as source_confirmed_fraud_amount,
        sum(amount_missing_flag)::number(38, 0) as missing_amount_count,
        sum(amount_parse_failure_flag)::number(38, 0) as amount_parse_failure_count,
        sum(transaction_timestamp_missing_flag)::number(38, 0) as missing_timestamp_count,
        sum(transaction_timestamp_parse_failure_flag)::number(38, 0) as timestamp_parse_failure_count,
        sum(fraud_label_missing_flag)::number(38, 0) as missing_fraud_label_count,
        sum(fraud_label_invalid_flag)::number(38, 0) as invalid_fraud_label_count,
        sum(user_id_missing_flag)::number(38, 0) as missing_user_id_count,
        sum(user_id_parse_failure_flag)::number(38, 0) as user_id_parse_failure_count,
        sum(mcc_missing_flag)::number(38, 0) as missing_mcc_count,
        sum(mcc_parse_failure_flag)::number(38, 0) as mcc_parse_failure_count,
        count_if(amount is not null)::number(38, 0) as valid_amount_count,
        min(transaction_date) as first_transaction_date,
        max(transaction_date) as last_transaction_date
    from {{ ref('stg_transactions') }}
),
fact_quality as (
    select
        count(*)::number(38, 0) as fact_transaction_count,
        sum(amount)::number(38, 2) as fact_transaction_amount,
        sum(is_fraud)::number(38, 0) as fact_confirmed_fraud_count,
        sum(iff(is_fraud = 1 and amount is not null, amount, 0))::number(38, 2) as fact_confirmed_fraud_amount,
        count_if(is_fraud in (0, 1))::number(38, 0) as eligible_labeled_transaction_count,
        sum(user_profile_matched_flag)::number(38, 0) as matched_user_profile_count,
        sum(iff(user_profile_matched_flag = 0, 1, 0))::number(38, 0) as unmatched_user_profile_count
    from {{ ref('fct_transactions') }}
),
location_quality as (
    select
        count_if(m.merchant_location_type = 'US_STATE')::number(38, 0) as us_state_transaction_count,
        count_if(m.merchant_location_type = 'NON_US_OR_UNMAPPED')::number(38, 0) as non_us_or_unmapped_transaction_count,
        count_if(m.merchant_location_type = 'UNKNOWN')::number(38, 0) as unknown_merchant_location_transaction_count,
        count_if(c.channel_name = 'ONLINE')::number(38, 0) as online_transaction_count
    from {{ ref('fct_transactions') }} f
    left join {{ ref('dim_merchant') }} m on f.merchant_key = m.merchant_key
    left join {{ ref('dim_channel') }} c on f.channel_key = c.channel_key
)
select
    current_timestamp()::timestamp_ntz as summary_generated_at,
    s.source_transaction_count,
    f.fact_transaction_count,
    (f.fact_transaction_count - s.source_transaction_count)::number(38, 0) as transaction_count_difference,
    s.source_transaction_amount,
    f.fact_transaction_amount,
    (f.fact_transaction_amount - s.source_transaction_amount)::number(38, 2) as transaction_amount_difference,
    s.source_confirmed_fraud_count,
    f.fact_confirmed_fraud_count,
    (f.fact_confirmed_fraud_count - s.source_confirmed_fraud_count)::number(38, 0) as fraud_count_difference,
    s.source_confirmed_fraud_amount,
    f.fact_confirmed_fraud_amount,
    (f.fact_confirmed_fraud_amount - s.source_confirmed_fraud_amount)::number(38, 2) as fraud_amount_difference,
    iff(
        s.source_transaction_count = f.fact_transaction_count
        and s.source_transaction_amount = f.fact_transaction_amount
        and s.source_confirmed_fraud_count = f.fact_confirmed_fraud_count
        and s.source_confirmed_fraud_amount = f.fact_confirmed_fraud_amount,
        'PASS', 'FAIL'
    ) as source_fact_reconciliation_status,
    s.valid_amount_count,
    s.missing_amount_count,
    s.amount_parse_failure_count,
    s.missing_timestamp_count,
    s.timestamp_parse_failure_count,
    s.missing_fraud_label_count,
    s.invalid_fraud_label_count,
    s.missing_user_id_count,
    s.user_id_parse_failure_count,
    s.missing_mcc_count,
    s.mcc_parse_failure_count,
    f.eligible_labeled_transaction_count,
    f.matched_user_profile_count,
    f.unmatched_user_profile_count,
    l.us_state_transaction_count,
    l.non_us_or_unmapped_transaction_count,
    l.unknown_merchant_location_transaction_count,
    l.online_transaction_count,
    s.first_transaction_date,
    s.last_transaction_date
from source_quality s
cross join fact_quality f
cross join location_quality l
