---
title: LoyaltyLens
description: Customer retention analytics for a gift card & loyalty platform, built end to end on Databricks, dbt and Salesforce.
---

```sql latest
select *
from loyaltylens.mart_retention_monthly
where nrr_ttm is not null
order by month desc
limit 1
```

```sql renewals
select
    count(*)                                                        as renewals_90d,
    sum(case when renewal_risk = 'High' then 1 else 0 end)          as high_risk,
    sum(case when renewal_risk <> 'Low' then arr_up_for_renewal else 0 end) as arr_at_risk
from loyaltylens.mart_renewal_risk
```

```sql retention
-- long format so the series names read as written (data-to-viz: minimise legend guesswork)
with last_18 as (
    select month, nrr_ttm, grr_ttm
    from loyaltylens.mart_retention_monthly
    where nrr_ttm is not null
    order by month desc
    limit 18
)
select month, 'NRR (with expansion)' as metric, nrr_ttm as retention from last_18
union all
select month, 'GRR (churn and downgrades only)', grr_ttm from last_18
order by month
```

<Alert status="info">
LoyaltyCo is a <b>fictional</b> company and every record here is synthetic, generated with planted churn patterns.
The pipeline, models and checks are real: no number on this site is typed in by hand.
</Alert>

## The scenario

LoyaltyCo sells gift card and loyalty programs to <Value data={latest} column=active_merchants /> active merchants (restaurants, cafes, salons, gyms, retailers) on annual contracts.
Leadership has four questions, each owned by a different stakeholder:

| Stakeholder | Question | Where it is answered |
|---|---|---|
| VP Customer Success | Which renewals in the next 90 days are at risk, and why? | [Renewal Risk](/renewal-risk) |
| CFO | What is our one retention number (GRR / NRR) and what drives it? | [Portfolio Overview](/portfolio) |
| Account Managers | How healthy is each of my accounts, inside Salesforce? | [Client 360](/clients) + Salesforce sync |
| Head of Data | Is the data documented and ready for AI / ML use? | [Metric Definitions](/metric-definitions), [How It's Built](/how-its-built) |

## Where things stand

<Grid cols=4>
<BigValue data={latest} value=ending_arr title="ARR" fmt='$#,##0.0,,"M"' />
<BigValue data={latest} value=nrr_ttm title="NRR (trailing 12m)" fmt=pct1 />
<BigValue data={latest} value=grr_ttm title="GRR (trailing 12m)" fmt=pct1 />
<BigValue data={renewals} value=arr_at_risk title="ARR at risk, next 90 days" fmt='$#,##0.0,"k"' />
</Grid>

<LineChart
    data={retention}
    x=month
    y=retention
    series=metric
    yFmt=pct0
    yMin=0.7
    markers=true
    seriesColors={{'NRR (with expansion)': '#2563eb', 'GRR (churn and downgrades only)': '#94a3b8'}}
    title="The gap between NRR and GRR is expansion revenue"
    subtitle="Trailing 12-month revenue retention, last 18 months. Dashed line = 100%, no revenue lost."
>
    <ReferenceLine y=1 />
</LineChart>

Of the <Value data={renewals} column=renewals_90d /> contracts renewing in the next 90 days, <Value data={renewals} column=high_risk /> are flagged high risk.
The [Renewal Risk](/renewal-risk) page ranks them and suggests an action for each.
