---
title: Client 360
---

```sql client
select *
from loyaltylens.mart_merchant_health
where merchant_id = '${params.merchant_id}'
```

```sql monthly
select *
from loyaltylens.mart_merchant_monthly
where merchant_id = '${params.merchant_id}'
order by month
```

```sql components
-- ranked weakest first (data-to-viz: rank your barplot); the main risk driver chosen by dbt
-- is highlighted, so ties resolve exactly as in the warehouse and in Salesforce
with c as (
    select 'Usage' as component, usage_score as score, 'Declining gift card sales' as driver from ${client}
    union all select 'Engagement', engagement_score, 'Low portal engagement' from ${client}
    union all select 'Support', support_score, 'Support friction' from ${client}
    union all select 'Adoption', adoption_score, 'Slow time-to-value' from ${client}
)
select
    c.component || ' (' || cast(round(c.score, 0) as integer) || ')' as component,
    round(c.score, 0) as score,
    case when c.driver = h.primary_risk_driver then 'Main driver' else 'Other' end as role
from c
cross join (select primary_risk_driver from ${client}) h
order by (c.driver = h.primary_risk_driver) desc, c.score, c.component
```

# <Value data={client} column=merchant_name />

<Value data={client} column=plan_tier /> plan · <Value data={client} column=industry /> · <Value data={client} column=region /> · owner <Value data={client} column=account_manager />

<Grid cols=4>
<BigValue data={client} value=health_score title="Health score" />
<BigValue data={client} value=health_tier title="Tier" />
<BigValue data={client} value=current_mrr title="MRR" fmt=usd0 />
<BigValue data={client} value=days_to_renewal title="Days to renewal" />
</Grid>

**Main risk driver:** <Value data={client} column=primary_risk_driver />

<BarChart
    data={components}
    x=component
    y=score
    series=role
    swapXY=true
    xMax=100
    yMax=100
    yFmt="#,##0"
    labels=true
    stackTotalLabel=false
    sort=false
    legend=false
    seriesColors={{'Main driver': '#b91c1c', Other: '#94a3b8'}}
    title="Health score components, main risk driver first"
    subtitle="Score in brackets, 0-100, higher is healthier; red = main risk driver (a score of 0 shows no bar)"
/>

<LineChart data={monthly} x=month y=gift_card_sales_amount yFmt=usd0 markers=true title="Gift card sales per month" />

<Grid cols=2>
<BarChart data={monthly} x=month y=portal_sessions fillColor="#94a3b8" title="Portal sessions per month" />
<BarChart data={monthly} x=month y=support_tickets yFmt="#,##0.0" fillColor="#94a3b8" title="Support tickets per month" />
</Grid>
