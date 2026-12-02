with dates as (
    select distinct transaction_date
    from {{ ref('stg_transactions') }}
    where transaction_date is not null
)
select
    to_number(to_char(transaction_date, 'YYYYMMDD'))::number(8, 0) as date_key,
    transaction_date,
    year(transaction_date)::number(4, 0) as calendar_year,
    date_trunc('MONTH', transaction_date)::date as month_start_date,
    to_char(transaction_date, 'YYYY-MM') as year_month,
    quarter(transaction_date)::number(1, 0) as calendar_quarter,
    month(transaction_date)::number(2, 0) as calendar_month,
    to_char(transaction_date, 'MMMM') as month_name,
    day(transaction_date)::number(2, 0) as day_of_month,
    dayofweekiso(transaction_date)::number(1, 0) as iso_day_of_week,
    to_char(transaction_date, 'DY') as day_name,
    weekiso(transaction_date)::number(2, 0) as iso_week
from dates
