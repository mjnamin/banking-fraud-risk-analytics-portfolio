-- Fail rows whose published risk score does not equal the documented rule weights.
select transaction_id, risk_score
from {{ ref('fct_transactions') }}
where risk_score is distinct from (
    high_amount_flag * 30
    + late_night_flag * 20
    + online_transaction_flag * 20
    + high_risk_mcc_flag * 20
    + error_flag * 10
    + out_of_state_flag * 10
)
