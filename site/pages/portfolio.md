---
title: Portfolio Overview
description: MRR bridge, retention and churn drivers across the merchant base.
---

```sql movements
-- Quarterly retention movements of existing merchants (new-merchant MRR is in the chart above).
-- Lines instead of a stacked bar (data-to-viz: stacked charts hide each component);
-- complete quarters only (respect time intervals), starting when renewals begin.
with q as (
    select
        date_trunc('quarter', month)  as quarter,
        sum(expansion_mrr)            as expansion_mrr,
        -sum(contraction_mrr)         as contraction_mrr,
        -sum(churned_mrr)             as churned_mrr
    from loyaltylens.mart_retention_monthly
    group by 1
    having count(*) = 3
),
active as (
    select * from q
    where quarter >= (select min(quarter) from q where expansion_mrr + contraction_mrr + churned_mrr > 0)
)
select quarter, 'Expansion' as movement, expansion_mrr as mrr from active
union all select quarter, 'Contraction', contraction_mrr from active
union all select quarter, 'Churn', churned_mrr from active
order by quarter
```

```sql mrr
select month, ending_mrr, active_merchants
from loyaltylens.mart_retention_monthly
order by month
```

```sql ttv
select
    ttv_bucket || ' (n=' || cast(reached_first_renewal as integer) || ')' as ttv_bucket_n,
    first_renewal_churn_rate,
    reached_first_renewal,
    case ttv_bucket
        when '0-14 days' then 1 when '15-30 days' then 2 when '31-45 days' then 3
        when '46+ days' then 4 else 5 end as sort_order
from loyaltylens.mart_ttv_cohorts
where reached_first_renewal > 0
order by sort_order
```

```sql segment_base
select
    plan_tier,
    case plan_tier when 'Starter' then 1 when 'Growth' then 2 else 3 end           as tier_order,
    case pos_integration when 'manual' then 'Manual setup' else 'POS-integrated' end as setup,
    sum(case when first_renewal_outcome <> 'pending' then 1 else 0 end)            as reached,
    sum(case when first_renewal_outcome = 'churned' then 1 else 0 end) * 1.0
        / nullif(sum(case when first_renewal_outcome <> 'pending' then 1 else 0 end), 0) as first_renewal_churn_rate
from loyaltylens.dim_merchants
group by 1, 2, 3
```

```sql segments
-- data-to-viz: show the sample size; rates on fewer than 10 renewals are hidden, not plotted
select * from ${segment_base} where reached >= 10 order by tier_order, setup
```

```sql segments_hidden
select
    count(*) as hidden_segments,
    string_agg(plan_tier || ' / ' || setup || ' (n=' || cast(reached as integer) || ')', ', ') as hidden_list
from ${segment_base}
where reached < 10
```

## Recurring revenue

<LineChart data={mrr} x=month y=ending_mrr yFmt=usd0k title="Ending MRR (CAD)" />

<LineChart
    data={movements}
    x=quarter
    y=mrr
    series=movement
    yFmt=usd0k
    markers=true
    seriesColors={{'Expansion': '#2563eb', 'Contraction': '#f59e0b', 'Churn': '#b91c1c'}}
    title="Churn, not downgrades, is where existing revenue leaks"
    subtitle="MRR gained (blue) and lost (orange, red) from existing merchants per quarter, complete quarters only"
/>

## What predicts churn?

**Time-to-value.** Merchants who take longer to sell their first gift card are much more likely to leave at their first renewal.

<BarChart
    data={ttv}
    x=ttv_bucket_n
    y=first_renewal_churn_rate
    yFmt=pct0
    labels=true
    sort=false
    fillColor="#2563eb"
    title="Slower time-to-value, more churn at first renewal"
    subtitle="First-renewal churn rate by days from signup to first gift card sale (n = merchants that reached renewal)"
/>

**Setup and plan.** Manual setups and smaller plans churn more than POS-integrated accounts.

<BarChart
    data={segments}
    x=plan_tier
    y=first_renewal_churn_rate
    series=setup
    type=grouped
    yFmt=pct0
    labels=true
    sort=false
    seriesColors={{'Manual setup': '#b91c1c', 'POS-integrated': '#94a3b8'}}
    title="Manual setups churn more than POS-integrated ones"
    subtitle="First-renewal churn rate by plan and setup"
/>

{#if segments_hidden[0].hidden_segments > 0}<span>Not shown because fewer than 10 merchants have reached renewal: <Value data={segments_hidden} column=hidden_list />.</span>{/if}

<Details title="How these numbers are calculated">
See [Metric Definitions](/metric-definitions). First-renewal churn only counts merchants whose first contract has already reached its end date.
</Details>
