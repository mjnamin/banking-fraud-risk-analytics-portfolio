with source_rows as (
    select
        metadata$filename::varchar as source_file,
        metadata$file_row_number::number(38, 0) as source_file_row_number,
        nullif(trim(user_id), '') as user_id_raw,
        nullif(trim(card_id), '') as card_id_raw,
        nullif(trim(year), '') as year_raw,
        nullif(trim(month), '') as month_raw,
        nullif(trim(day), '') as day_raw,
        nullif(trim(time), '') as time_raw,
        nullif(trim(amount), '') as amount_raw,
        nullif(trim(use_chip), '') as use_chip_raw,
        nullif(trim(merchant_name), '') as merchant_id_raw,
        nullif(trim(merchant_city), '') as merchant_city_raw,
        nullif(trim(merchant_state), '') as merchant_state_raw,
        nullif(trim(zip), '') as merchant_zip_raw,
        nullif(trim(mcc), '') as mcc_raw,
        nullif(trim(errors), '') as error_raw,
        nullif(trim(is_fraud), '') as is_fraud_raw
    from {{ source('banking_analytics', 'transactions_external') }}
),
typed as (
    select
        source_file,
        source_file_row_number as transaction_id,
        source_file_row_number,
        try_to_number(user_id_raw, 38, 0)::number(38, 0) as user_id,
        try_to_number(card_id_raw, 38, 0)::number(38, 0) as card_id,
        try_to_timestamp_ntz(
            lpad(to_varchar(try_to_number(year_raw, 4, 0)), 4, '0')
            || '-' || lpad(to_varchar(try_to_number(month_raw, 2, 0)), 2, '0')
            || '-' || lpad(to_varchar(try_to_number(day_raw, 2, 0)), 2, '0')
            || ' ' || time_raw,
            'YYYY-MM-DD HH24:MI'
        ) as transaction_timestamp,
        try_to_decimal(regexp_replace(amount_raw, '[$,]', ''), 12, 2)::number(12, 2) as amount,
        upper(trim(regexp_replace(use_chip_raw, ' Transaction$', ''))) as transaction_channel,
        try_to_number(merchant_id_raw, 38, 0)::number(38, 0) as merchant_id,
        nullif(trim(merchant_city_raw), '') as merchant_city,
        upper(nullif(trim(merchant_state_raw), '')) as merchant_state,
        nullif(trim(merchant_zip_raw), '') as merchant_zip,
        try_to_number(mcc_raw, 4, 0)::number(4, 0) as mcc,
        coalesce(nullif(trim(error_raw), ''), 'None') as error_type,
        case upper(trim(is_fraud_raw))
            when 'YES' then 1
            when 'NO' then 0
            else null
        end::number(1, 0) as is_fraud,
        (user_id_raw is null)::number(1, 0) as user_id_missing_flag,
        (user_id_raw is not null and try_to_number(user_id_raw, 38, 0) is null)::number(1, 0) as user_id_parse_failure_flag,
        (amount_raw is null)::number(1, 0) as amount_missing_flag,
        (amount_raw is not null and try_to_decimal(regexp_replace(amount_raw, '[$,]', ''), 12, 2) is null)::number(1, 0) as amount_parse_failure_flag,
        (year_raw is null or month_raw is null or day_raw is null or time_raw is null)::number(1, 0) as transaction_timestamp_missing_flag,
        (year_raw is not null and month_raw is not null and day_raw is not null and time_raw is not null
            and try_to_timestamp_ntz(
                lpad(to_varchar(try_to_number(year_raw, 4, 0)), 4, '0')
                || '-' || lpad(to_varchar(try_to_number(month_raw, 2, 0)), 2, '0')
                || '-' || lpad(to_varchar(try_to_number(day_raw, 2, 0)), 2, '0')
                || ' ' || time_raw,
                'YYYY-MM-DD HH24:MI'
            ) is null)::number(1, 0) as transaction_timestamp_parse_failure_flag,
        (is_fraud_raw is null)::number(1, 0) as fraud_label_missing_flag,
        (is_fraud_raw is not null and upper(trim(is_fraud_raw)) not in ('YES', 'NO'))::number(1, 0) as fraud_label_invalid_flag,
        (mcc_raw is null)::number(1, 0) as mcc_missing_flag,
        (mcc_raw is not null and try_to_number(mcc_raw, 4, 0) is null)::number(1, 0) as mcc_parse_failure_flag
    from source_rows
),
standardized as (
    select
        *,
        to_date(transaction_timestamp) as transaction_date,
        date_part('HOUR', transaction_timestamp)::number(2, 0) as transaction_hour,
        case dayofweekiso(transaction_timestamp)
            when 1 then 'Monday'
            when 2 then 'Tuesday'
            when 3 then 'Wednesday'
            when 4 then 'Thursday'
            when 5 then 'Friday'
            when 6 then 'Saturday'
            when 7 then 'Sunday'
            else null
        end as transaction_day_name,
        to_char(transaction_timestamp, 'YYYY-MM') as transaction_month,
        iff(error_type = 'None', 0, 1)::number(1, 0) as error_flag
    from typed
),
deduplicated as (
    select
        *,
        row_number() over (
            partition by transaction_id
            order by source_file_row_number, source_file
        ) as _row_rank
    from standardized
)
select
    transaction_id,
    source_file,
    source_file_row_number,
    user_id,
    card_id,
    transaction_timestamp,
    transaction_date,
    transaction_hour,
    transaction_day_name,
    transaction_month,
    amount,
    transaction_channel,
    merchant_id,
    merchant_city,
    merchant_state,
    merchant_zip,
    mcc,
    error_type,
    error_flag,
    is_fraud,
    user_id_missing_flag,
    user_id_parse_failure_flag,
    amount_missing_flag,
    amount_parse_failure_flag,
    transaction_timestamp_missing_flag,
    transaction_timestamp_parse_failure_flag,
    fraud_label_missing_flag,
    fraud_label_invalid_flag,
    mcc_missing_flag,
    mcc_parse_failure_flag
from deduplicated
where _row_rank = 1
