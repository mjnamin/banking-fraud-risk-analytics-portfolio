select
    user_id,
    age_group,
    fico_band,
    state as customer_state,
    case
        when yearly_income < 25000 then 'Under $25K'
        when yearly_income < 50000 then '$25K-$49K'
        when yearly_income < 100000 then '$50K-$99K'
        when yearly_income < 200000 then '$100K-$199K'
        when yearly_income >= 200000 then '$200K+'
        else 'Unknown'
    end as income_band,
    case
        when debt_to_income_ratio < 0.2 then 'Under 20%'
        when debt_to_income_ratio < 0.4 then '20%-39%'
        when debt_to_income_ratio < 0.6 then '40%-59%'
        when debt_to_income_ratio >= 0.6 then '60%+'
        else 'Unknown'
    end as debt_to_income_band,
    case
        when num_credit_cards < 2 then '1'
        when num_credit_cards < 4 then '2-3'
        when num_credit_cards < 6 then '4-5'
        when num_credit_cards >= 6 then '6+'
        else 'Unknown'
    end as credit_card_count_band
from {{ ref('stg_users') }}
