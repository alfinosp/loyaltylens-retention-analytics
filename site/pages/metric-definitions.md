---
title: Metric Definitions
description: One definition per metric, shared by the warehouse, Salesforce and this site.
---

```sql metrics
select * from loyaltylens.metric_definitions
```

Every metric on this site has exactly one definition. They live in the dbt project as a seed (`dbt/seeds/metric_definitions.csv`)
and in the model documentation, which is published to Unity Catalog as table and column comments.
That way an analyst, an AI assistant or this site all read the same definition.

<DataTable data={metrics} rows=all wrapTitles=true>
    <Column id=metric title="Metric" />
    <Column id=stakeholder title="Main user" />
    <Column id=definition title="Definition" wrap=true />
    <Column id=formula title="Formula" wrap=true />
    <Column id=model title="dbt model" />
</DataTable>

## Health score

| Component | Weight | What it measures |
|---|---|---|
| Usage | 35% | Gift card sales in the last 30 days vs the merchant's own 90-day baseline |
| Engagement | 25% | Portal sessions in the last 30 days vs baseline |
| Support | 25% | Billing, bug and integration tickets, low CSAT, cancellation requests (last 90 days) |
| Adoption | 15% | Time-to-value: days from signup to first gift card sale |

Merchants with less than 120 days of history get a neutral 70 on usage and engagement, since they have no baseline yet.
Tiers: **Healthy** at 70 or above, **Watch** from 45 to 69, **At Risk** below 45.
