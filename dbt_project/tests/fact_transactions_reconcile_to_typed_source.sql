-- The dbt fact must preserve the audited one-row-per-transaction source totals.
with source_totals as (
    select
        count(*) as transaction_count,
        sum(amount) as total_amount,
        sum(is_fraud) as fraud_count,
        sum(iff(is_fraud = 1, amount, 0)) as fraud_amount
    from {{ ref('stg_transactions') }}
),
fact_totals as (
    select
        count(*) as transaction_count,
        sum(amount) as total_amount,
        sum(is_fraud) as fraud_count,
        sum(iff(is_fraud = 1, amount, 0)) as fraud_amount
    from {{ ref('fct_transactions') }}
)
select *
from source_totals s
cross join fact_totals f
where s.transaction_count is distinct from f.transaction_count
   or s.total_amount is distinct from f.total_amount
   or s.fraud_count is distinct from f.fraud_count
   or s.fraud_amount is distinct from f.fraud_amount
