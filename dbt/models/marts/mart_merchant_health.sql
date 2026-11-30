-- Health score (0-100) for every active merchant, plus the features behind it.
-- This doubles as the "AI-ready" feature table: every column is documented in
-- _marts.yml and the descriptions are persisted to Unity Catalog as comments.
with merchants as (
    select * from {{ ref('dim_merchants') }} where status = 'active'
),

features as (
    select * from {{ ref('int_merchant_activity_windows') }}
),

scored as (
    select
        m.merchant_id,
        m.merchant_name,
        m.industry,
        m.region,
        m.plan_tier,
        m.account_manager,
        m.pos_integration,
        m.current_mrr,
        m.current_arr,
        m.next_renewal_date,
        {{ days_between(as_of_date(), 'm.next_renewal_date') }} as days_to_renewal,
        m.tenure_days,
        m.time_to_value_days,
        f.sales_last_30d,
        f.sales_baseline_30d,
        f.sessions_last_30d,
        f.sessions_baseline_30d,
        f.tickets_last_90d,
        f.negative_tickets_last_90d,
        f.open_tickets,
        f.avg_csat_last_90d,
        f.has_cancellation_request,

        -- usage: are gift card sales holding up against the merchant's own baseline?
        case when m.tenure_days < 120 then 70
             else {{ trend_score('f.sales_last_30d', 'f.sales_baseline_30d') }} end      as usage_score,
        -- engagement: is anyone still logging into the portal?
        case when m.tenure_days < 120 then 70
             else {{ trend_score('f.sessions_last_30d', 'f.sessions_baseline_30d') }} end as engagement_score,
        -- support: friction and sentiment
        greatest(0,
            100
            - 10 * f.negative_tickets_last_90d
            - case when f.avg_csat_last_90d < 3 then 25
                   when f.avg_csat_last_90d < 4 then 10 else 0 end
            - case when f.has_cancellation_request then 60 else 0 end
        )                                                                                 as support_score,
        -- adoption: how fast did they get value?
        case
            when m.time_to_value_days is null then 0
            when m.time_to_value_days <= 14   then 100
            when m.time_to_value_days <= 30   then 80
            when m.time_to_value_days <= 45   then 60
            when m.time_to_value_days <= 90   then 30
            else 10
        end                                                                               as adoption_score
    from merchants m
    left join features f on f.merchant_id = m.merchant_id
),

final as (
    select
        *,
        round(0.35 * usage_score + 0.25 * engagement_score
              + 0.25 * support_score + 0.15 * adoption_score, 0) as health_score
    from scored
)

select
    *,
    case
        when health_score >= 70 then 'Healthy'
        when health_score >= 45 then 'Watch'
        else 'At Risk'
    end as health_tier,
    case
        when usage_score      = least(usage_score, engagement_score, support_score, adoption_score)
            then 'Declining gift card sales'
        when support_score    = least(usage_score, engagement_score, support_score, adoption_score)
            then 'Support friction'
        when engagement_score = least(usage_score, engagement_score, support_score, adoption_score)
            then 'Low portal engagement'
        else 'Slow time-to-value'
    end as primary_risk_driver,
    {{ as_of_date() }} as scored_as_of
from final
