-- Renewals due in the next 90 days, ranked for the Customer Success team.
select
    merchant_id,
    merchant_name,
    plan_tier,
    industry,
    account_manager,
    next_renewal_date,
    days_to_renewal,
    current_mrr,
    current_arr                                   as arr_up_for_renewal,
    health_score,
    health_tier,
    case health_tier
        when 'At Risk' then 'High'
        when 'Watch'   then 'Medium'
        else 'Low'
    end                                           as renewal_risk,
    primary_risk_driver,
    case primary_risk_driver
        when 'Declining gift card sales' then 'POS check + gift card promo'
        when 'Support friction'          then 'Escalate tickets, exec call'
        when 'Low portal engagement'     then 'Portal training / QBR'
        else 'Re-onboarding session'
    end                                           as recommended_action,
    has_cancellation_request,
    scored_as_of
from {{ ref('mart_merchant_health') }}
where next_renewal_date >= {{ as_of_date() }}
  and next_renewal_date <  {{ add_days(as_of_date(), 90) }}
