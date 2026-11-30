select
    merchant_id,
    merchant_name,
    industry,
    region,
    plan_tier,
    cast(locations_count as int) as locations_count,
    pos_integration,
    cast(signup_date as date)    as signup_date,
    account_manager
from {{ source('bronze', 'merchants') }}
