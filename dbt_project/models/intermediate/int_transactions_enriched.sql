with amount_threshold as (
    select approx_percentile(amount, 0.95)::number(12, 2) as amount_p95
    from {{ ref('stg_transactions') }}
    where amount is not null
),
joined as (
    select
        t.transaction_id,
        t.source_file,
        t.source_file_row_number,
        t.user_id,
        t.card_id,
        t.transaction_timestamp,
        t.transaction_date,
        t.transaction_hour,
        t.transaction_day_name,
        t.transaction_month,
        t.amount,
        t.transaction_channel,
        t.merchant_id,
        t.merchant_city,
        t.merchant_state,
        t.merchant_zip,
        t.mcc,
        t.error_type,
        t.error_flag,
        t.is_fraud,
        u.state as customer_state,
        t.user_id_missing_flag,
        t.user_id_parse_failure_flag,
        t.amount_missing_flag,
        t.amount_parse_failure_flag,
        t.transaction_timestamp_missing_flag,
        t.transaction_timestamp_parse_failure_flag,
        t.fraud_label_missing_flag,
        t.fraud_label_invalid_flag,
        t.mcc_missing_flag,
        t.mcc_parse_failure_flag,
        (u.user_id is not null)::number(1, 0) as user_profile_matched_flag,
        p.amount_p95
    from {{ ref('stg_transactions') }} t
    left join {{ ref('stg_users') }} u
        on t.user_id = u.user_id
    cross join amount_threshold p
),
features as (
    select
        *,
        iff(merchant_state is not null and customer_state is not null and merchant_state <> customer_state, 1, 0)::number(1, 0) as out_of_state_flag,
        iff(transaction_channel = 'ONLINE', 1, 0)::number(1, 0) as online_transaction_flag,
        iff(transaction_hour between 0 and 5, 1, 0)::number(1, 0) as late_night_flag,
        iff(amount is not null and amount >= amount_p95, 1, 0)::number(1, 0) as high_amount_flag,
        iff(mcc in ({{ var('high_risk_mcc_codes') | join(', ') }}), 1, 0)::number(1, 0) as high_risk_mcc_flag
    from joined
),
scored as (
    select
        *,
        (high_amount_flag * 30
         + late_night_flag * 20
         + online_transaction_flag * 20
         + high_risk_mcc_flag * 20
         + error_flag * 10
         + out_of_state_flag * 10)::number(3, 0) as risk_score
    from features
)
select
    *,
    case
        when risk_score < 30 then 'Low Risk'
        when risk_score < 60 then 'Medium Risk'
        else 'High Risk'
    end as risk_level
from scored
