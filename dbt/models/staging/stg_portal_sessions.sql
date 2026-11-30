select
    session_id,
    merchant_id,
    portal_user,
    cast(session_started_at as timestamp)  as session_started_at,
    cast(session_started_at as date)       as session_date,
    cast(duration_minutes as int)          as duration_minutes,
    feature_used
from {{ source('bronze', 'portal_sessions') }}
