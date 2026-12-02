select distinct
    md5(upper(coalesce(transaction_channel, 'UNKNOWN'))) as channel_key,
    upper(coalesce(transaction_channel, 'UNKNOWN')) as channel_name
from {{ ref('stg_transactions') }}
