-- First-renewal outcome by time-to-value bucket: does slow activation predict churn?
select
    ttv_bucket,
    count(*)                                                                 as merchants,
    sum(case when first_renewal_outcome <> 'pending' then 1 else 0 end)      as reached_first_renewal,
    sum(case when first_renewal_outcome = 'churned' then 1 else 0 end)       as churned_at_first_renewal,
    sum(case when first_renewal_outcome = 'churned' then 1 else 0 end) * 1.0
        / nullif(sum(case when first_renewal_outcome <> 'pending' then 1 else 0 end), 0)
                                                                             as first_renewal_churn_rate,
    {{ median('time_to_value_days') }}                                       as median_ttv_days
from {{ ref('dim_merchants') }}
group by ttv_bucket
