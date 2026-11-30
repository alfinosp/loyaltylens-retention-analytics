select
    ticket_id,
    merchant_id,
    cast(created_at as timestamp)   as created_at,
    cast(created_at as date)        as created_date,
    cast(resolved_at as timestamp)  as resolved_at,
    resolved_at is null             as is_open,
    category,
    priority,
    cast(csat_score as int)         as csat_score,
    category in ('billing', 'bug', 'integration', 'cancellation_request') as is_negative_signal
from {{ source('bronze', 'support_tickets') }}
