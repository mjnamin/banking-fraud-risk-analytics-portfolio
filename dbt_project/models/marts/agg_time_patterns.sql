with fact_dimensions as (
    select
        d.month_start_date,
        d.year_month,
        d.iso_day_of_week,
        d.day_name,
        t.hour_key,
        t.hour_label,
        t.daypart,
        c.channel_name,
        f.is_fraud,
        f.amount
    from {{ ref('fct_transactions') }} f
    inner join {{ ref('dim_date') }} d on f.date_key = d.date_key
    inner join {{ ref('dim_time') }} t on f.hour_key = t.hour_key
    inner join {{ ref('dim_channel') }} c on f.channel_key = c.channel_key
)
select
    month_start_date,
    year_month,
    iso_day_of_week,
    day_name,
    hour_key,
    hour_label,
    daypart,
    channel_name,
    count(*)::number(38, 0) as transaction_count,
    sum(iff(is_fraud in (0, 1), 1, 0))::number(38, 0) as eligible_transaction_count,
    sum(iff(is_fraud = 1, 1, 0))::number(38, 0) as confirmed_fraud_count,
    sum(iff(is_fraud in (0, 1) and amount is not null, amount, 0))::number(38, 2) as eligible_transaction_amount,
    sum(iff(is_fraud = 1 and amount is not null, amount, 0))::number(38, 2) as confirmed_fraud_amount
from fact_dimensions
group by month_start_date, year_month, iso_day_of_week, day_name, hour_key, hour_label, daypart, channel_name
