-- Company-level revenue retention by month: MRR bridge + trailing-12-month GRR / NRR.
with movements as (
    select * from {{ ref('fct_mrr_movements') }}
),

bridge as (
    select
        month,
        sum(prev_mrr)                                                                      as starting_mrr,
        sum(case when movement_type in ('new', 'reactivation') then mrr_change else 0 end) as new_mrr,
        sum(case when movement_type = 'expansion'   then mrr_change else 0 end)            as expansion_mrr,
        sum(case when movement_type = 'contraction' then mrr_change else 0 end)            as contraction_mrr,
        sum(case when movement_type = 'churn'       then mrr_change else 0 end)            as churned_mrr,
        sum(mrr)                                                                           as ending_mrr,
        sum(case when mrr > 0 then 1 else 0 end)                                           as active_merchants,
        sum(case when movement_type = 'new'   then 1 else 0 end)                           as new_merchants,
        sum(case when movement_type = 'churn' then 1 else 0 end)                           as churned_merchants
    from movements
    group by month
),

-- Cohort = merchants paying 12 months ago. NRR = their MRR today / their MRR then.
-- GRR caps each merchant at their starting MRR, so expansion cannot hide churn.
ttm as (
    select
        cur.month,
        sum(prior.mrr)                   as cohort_mrr_12m_ago,
        sum(cur.mrr)                     as cohort_mrr_now,
        sum(least(cur.mrr, prior.mrr))   as cohort_mrr_now_capped
    from {{ ref('int_merchant_month_mrr') }} cur
    join {{ ref('int_merchant_month_mrr') }} prior
        on prior.merchant_id = cur.merchant_id
       and prior.month = {{ add_months('cur.month', -12) }}
    where prior.mrr > 0
    group by cur.month
)

select
    b.month,
    b.starting_mrr,
    b.new_mrr,
    b.expansion_mrr,
    b.contraction_mrr,
    b.churned_mrr,
    b.ending_mrr,
    b.ending_mrr * 12                                          as ending_arr,
    b.active_merchants,
    b.new_merchants,
    b.churned_merchants,
    b.churned_merchants * 1.0
        / nullif(b.active_merchants + b.churned_merchants - b.new_merchants, 0)
                                                               as logo_churn_rate,
    t.cohort_mrr_12m_ago,
    t.cohort_mrr_now / nullif(t.cohort_mrr_12m_ago, 0)         as nrr_ttm,
    t.cohort_mrr_now_capped / nullif(t.cohort_mrr_12m_ago, 0)  as grr_ttm
from bridge b
left join ttm t on t.month = b.month
