with source_rows as (
    select
        metadata$filename::varchar as source_file,
        metadata$file_row_number::number(38, 0) as source_file_row_number,
        metadata$file_row_number::number(38, 0) - 1 as user_id,
        try_to_number(nullif(trim(current_age), ''), 3, 0)::number(3, 0) as current_age,
        nullif(trim(gender), '') as gender,
        nullif(trim(city), '') as city,
        upper(nullif(trim(state), '')) as state,
        try_to_decimal(regexp_replace(nullif(trim(yearly_income_person), ''), '[$,]', ''), 12, 2)::number(12, 2) as yearly_income,
        try_to_decimal(regexp_replace(nullif(trim(total_debt), ''), '[$,]', ''), 12, 2)::number(12, 2) as total_debt,
        try_to_number(nullif(trim(fico_score), ''), 3, 0)::number(3, 0) as fico_score,
        try_to_number(nullif(trim(num_credit_cards), ''), 3, 0)::number(3, 0) as num_credit_cards
    from {{ source('banking_analytics', 'users_external') }}
),
derived as (
    select
        *,
        case
            when current_age >= 0 and current_age < 25 then 'Under 25'
            when current_age < 35 then '25-34'
            when current_age < 45 then '35-44'
            when current_age < 55 then '45-54'
            when current_age < 65 then '55-64'
            when current_age >= 65 then '65+'
            else null
        end as age_group,
        case
            when fico_score >= 300 and fico_score < 580 then 'Poor'
            when fico_score >= 580 and fico_score < 670 then 'Fair'
            when fico_score >= 670 and fico_score < 740 then 'Good'
            when fico_score >= 740 and fico_score < 800 then 'Very Good'
            when fico_score >= 800 and fico_score <= 850 then 'Exceptional'
            else null
        end as fico_band,
        iff(yearly_income > 0, round(total_debt / nullif(yearly_income, 0), 4), null)::number(12, 4) as debt_to_income_ratio
    from source_rows
),
deduplicated as (
    select
        *,
        row_number() over (
            partition by user_id
            order by source_file_row_number, source_file
        ) as _row_rank
    from derived
)
select
    source_file,
    source_file_row_number,
    user_id,
    current_age,
    gender,
    city,
    state,
    yearly_income,
    total_debt,
    fico_score,
    num_credit_cards,
    age_group,
    fico_band,
    debt_to_income_ratio
from deduplicated
where _row_rank = 1

