-- Merchant x month trend table that powers the Client 360 page.
with activity as (
    select
        merchant_id,
        {{ month_start('activity_date') }}  as month,
        sum(gift_cards_sold)                as gift_cards_sold,
        sum(gift_card_sales_amount)         as gift_card_sales_amount,
        sum(loyalty_visits)                 as loyalty_visits
    from {{ ref('stg_daily_activity') }}
    group by 1, 2
),

sessions as (
    select merchant_id, {{ month_start('session_date') }} as month, count(*) as portal_sessions
    from {{ ref('stg_portal_sessions') }}
    group by 1, 2
),

tickets as (
    select
        merchant_id,
        {{ month_start('created_date') }}  as month,
        count(*)                           as support_tickets,
        avg(csat_score)                    as avg_csat
    from {{ ref('stg_support_tickets') }}
    group by 1, 2
)

select
    g.merchant_id,
    g.month,
    g.mrr,
    coalesce(a.gift_cards_sold, 0)         as gift_cards_sold,
    coalesce(a.gift_card_sales_amount, 0)  as gift_card_sales_amount,
    coalesce(a.loyalty_visits, 0)          as loyalty_visits,
    coalesce(s.portal_sessions, 0)         as portal_sessions,
    coalesce(t.support_tickets, 0)         as support_tickets,
    t.avg_csat
from {{ ref('int_merchant_month_mrr') }} g
left join activity a on a.merchant_id = g.merchant_id and a.month = g.month
left join sessions s on s.merchant_id = g.merchant_id and s.month = g.month
left join tickets  t on t.merchant_id = g.merchant_id and t.month = g.month
where g.mrr > 0
