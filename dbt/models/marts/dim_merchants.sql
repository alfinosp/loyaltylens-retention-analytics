with merchants as (
    select * from {{ ref('stg_merchants') }}
),

first_sale as (
    select merchant_id, min(activity_date) as first_sale_date
    from {{ ref('stg_daily_activity') }}
    where gift_cards_sold > 0
    group by merchant_id
),

latest_month as (
    select max(month) as month from {{ ref('int_merchant_month_mrr') }}
),

current_mrr as (
    select g.merchant_id, g.mrr
    from {{ ref('int_merchant_month_mrr') }} g
    join latest_month l on g.month = l.month
),

churn as (
    select merchant_id, min(month) as churn_month
    from {{ ref('fct_mrr_movements') }}
    where movement_type = 'churn'
    group by merchant_id
),

contracts as (
    select
        merchant_id,
        max(case when contract_status = 'active' then contract_end_date end) as next_renewal_date,
        max(case when contract_term = 1 then contract_status end)            as first_term_status
    from {{ ref('stg_contracts') }}
    group by merchant_id
),

joined as (
    select
        m.*,
        f.first_sale_date,
        {{ days_between('m.signup_date', 'f.first_sale_date') }}  as time_to_value_days,
        coalesce(c.mrr, 0)                                        as current_mrr,
        ch.churn_month,
        k.next_renewal_date,
        k.first_term_status
    from merchants m
    left join first_sale  f  on f.merchant_id  = m.merchant_id
    left join current_mrr c  on c.merchant_id  = m.merchant_id
    left join churn       ch on ch.merchant_id = m.merchant_id
    left join contracts   k  on k.merchant_id  = m.merchant_id
)

select
    merchant_id,
    merchant_name,
    industry,
    region,
    plan_tier,
    locations_count,
    pos_integration,
    account_manager,
    signup_date,
    concat(cast(year(signup_date) as string), '-Q', cast(quarter(signup_date) as string)) as signup_cohort,
    first_sale_date,
    time_to_value_days,
    case
        when time_to_value_days is null then 'Not activated'
        when time_to_value_days <= 14   then '0-14 days'
        when time_to_value_days <= 30   then '15-30 days'
        when time_to_value_days <= 45   then '31-45 days'
        else '46+ days'
    end                                                          as ttv_bucket,
    current_mrr,
    current_mrr * 12                                             as current_arr,
    case when current_mrr > 0 then 'active' else 'churned' end   as status,
    churn_month,
    next_renewal_date,
    case first_term_status
        when 'cancelled' then 'churned'
        when 'renewed'   then 'renewed'
        else 'pending'
    end                                                          as first_renewal_outcome,
    {{ days_between('signup_date', as_of_date()) }}              as tenure_days
from joined
