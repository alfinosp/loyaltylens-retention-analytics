-- One row per merchant per month with MRR and its movement vs the prior month.
with base as (
    select
        merchant_id,
        month,
        mrr,
        lag(mrr) over (partition by merchant_id order by month) as prev_mrr
    from {{ ref('int_merchant_month_mrr') }}
)

select
    merchant_id,
    month,
    mrr,
    coalesce(prev_mrr, 0) as prev_mrr,
    case
        when prev_mrr is null         then 'new'
        when prev_mrr = 0 and mrr > 0 then 'reactivation'
        when prev_mrr > 0 and mrr = 0 then 'churn'
        when mrr > prev_mrr           then 'expansion'
        when mrr < prev_mrr           then 'contraction'
        else 'flat'
    end                           as movement_type,
    mrr - coalesce(prev_mrr, 0)   as mrr_change
from base
where not (coalesce(prev_mrr, 0) = 0 and mrr = 0)
