with merchant_locations as (
    select distinct
        merchant_id,
        merchant_city,
        merchant_state,
        merchant_zip,
        mcc
    from {{ ref('stg_transactions') }}
),
state_classified as (
    select
        *,
        case
            when merchant_state is null then 'UNKNOWN'
            when merchant_state in (
                'AL','AK','AZ','AR','CA','CO','CT','DE','FL','GA','HI','ID','IL','IN','IA','KS','KY','LA',
                'ME','MD','MA','MI','MN','MS','MO','MT','NE','NV','NH','NJ','NM','NY','NC','ND','OH','OK',
                'OR','PA','RI','SC','SD','TN','TX','UT','VT','VA','WA','WV','WI','WY','DC'
            ) then 'US_STATE'
            else 'NON_US_OR_UNMAPPED'
        end as merchant_location_type
    from merchant_locations
)
select
    md5(to_json(array_construct(
        s.merchant_id, s.merchant_city, s.merchant_state, s.merchant_zip, s.mcc
    ))) as merchant_key,
    s.merchant_id,
    s.merchant_city,
    s.merchant_state,
    s.merchant_location_type,
    s.merchant_zip,
    s.mcc,
    coalesce(l.mcc_description, 'MCC ' || coalesce(s.mcc::varchar, 'UNKNOWN') || ' (description unavailable)') as mcc_description,
    coalesce(l.mcc_category, 'Unmapped') as mcc_category,
    iff(l.mcc is null, 'UNMAPPED', 'VISA_MANUAL') as mcc_description_source
from state_classified s
left join {{ ref('mcc_lookup') }} l
    on s.mcc = l.mcc
