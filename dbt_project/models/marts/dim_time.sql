with hours as (
    select seq4()::number(2, 0) as hour_number
    from table(generator(rowcount => 24))
)
select
    hour_number as hour_key,
    hour_number,
    lpad(hour_number::varchar, 2, '0') || ':00' as hour_label,
    case
        when hour_number between 0 and 5 then 'Overnight'
        when hour_number between 6 and 11 then 'Morning'
        when hour_number between 12 and 17 then 'Afternoon'
        else 'Evening'
    end as daypart,
    iff(hour_number between 0 and 5, 1, 0)::number(1, 0) as is_overnight_flag
from hours
