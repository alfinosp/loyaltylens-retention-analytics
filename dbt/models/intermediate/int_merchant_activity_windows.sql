-- Behavioural features over trailing windows relative to the as-of date:
-- "recent" = last 30 days, "baseline" = the 90 days before that, scaled to 30 days.
with activity as (
    select
        merchant_id,
        sum(case when activity_date >= {{ add_days(as_of_date(), -30) }}
                 then gift_card_sales_amount else 0 end)                   as sales_last_30d,
        sum(case when activity_date <  {{ add_days(as_of_date(), -30) }}
                 then gift_card_sales_amount else 0 end) / 3.0             as sales_baseline_30d,
        sum(case when activity_date >= {{ add_days(as_of_date(), -30) }}
                 then loyalty_visits else 0 end)                           as loyalty_visits_last_30d
    from {{ ref('stg_daily_activity') }}
    where activity_date >= {{ add_days(as_of_date(), -120) }}
      and activity_date <  {{ as_of_date() }}
    group by merchant_id
),

sessions as (
    select
        merchant_id,
        sum(case when session_date >= {{ add_days(as_of_date(), -30) }} then 1 else 0 end)       as sessions_last_30d,
        sum(case when session_date <  {{ add_days(as_of_date(), -30) }} then 1 else 0 end) / 3.0 as sessions_baseline_30d
    from {{ ref('stg_portal_sessions') }}
    where session_date >= {{ add_days(as_of_date(), -120) }}
      and session_date <  {{ as_of_date() }}
    group by merchant_id
),

tickets as (
    select
        merchant_id,
        count(*)                                                    as tickets_last_90d,
        sum(case when is_negative_signal then 1 else 0 end)         as negative_tickets_last_90d,
        sum(case when is_open then 1 else 0 end)                    as open_tickets,
        avg(csat_score)                                             as avg_csat_last_90d,
        max(case when category = 'cancellation_request' then 1 else 0 end) = 1
                                                                    as has_cancellation_request
    from {{ ref('stg_support_tickets') }}
    where created_date >= {{ add_days(as_of_date(), -90) }}
      and created_date <  {{ as_of_date() }}
    group by merchant_id
)

select
    m.merchant_id,
    coalesce(a.sales_last_30d, 0)               as sales_last_30d,
    coalesce(a.sales_baseline_30d, 0)           as sales_baseline_30d,
    coalesce(a.loyalty_visits_last_30d, 0)      as loyalty_visits_last_30d,
    coalesce(s.sessions_last_30d, 0)            as sessions_last_30d,
    coalesce(s.sessions_baseline_30d, 0)        as sessions_baseline_30d,
    coalesce(t.tickets_last_90d, 0)             as tickets_last_90d,
    coalesce(t.negative_tickets_last_90d, 0)    as negative_tickets_last_90d,
    coalesce(t.open_tickets, 0)                 as open_tickets,
    t.avg_csat_last_90d,
    coalesce(t.has_cancellation_request, false) as has_cancellation_request
from {{ ref('stg_merchants') }} m
left join activity a on a.merchant_id = m.merchant_id
left join sessions s on s.merchant_id = m.merchant_id
left join tickets  t on t.merchant_id = m.merchant_id
