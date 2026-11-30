---
title: Renewal Risk
description: Contracts renewing in the next 90 days, ranked by health score, with a recommended action.
---

```sql summary
select
    renewal_risk,
    count(*)                 as merchants,
    sum(arr_up_for_renewal)  as arr,
    case renewal_risk when 'High' then 1 when 'Medium' then 2 else 3 end as sort_order
from loyaltylens.mart_renewal_risk
group by renewal_risk
order by sort_order
```

```sql risk_list
select
    merchant_name,
    '/clients/' || merchant_id        as client_link,
    renewal_risk,
    health_score,
    next_renewal_date,
    days_to_renewal,
    arr_up_for_renewal,
    primary_risk_driver,
    recommended_action,
    account_manager
from loyaltylens.mart_renewal_risk
where renewal_risk like '${inputs.risk.value}'
order by health_score asc, arr_up_for_renewal desc
```

```sql risk_options
select distinct renewal_risk from loyaltylens.mart_renewal_risk
```

For the VP of Customer Success: every active contract that renews in the next 90 days, scored on usage, portal engagement, support friction and adoption.
Accounts are sorted worst health first. The same score is synced to the Account record in Salesforce.

<BarChart
    data={summary}
    x=renewal_risk
    y=arr
    series=renewal_risk
    yFmt=usd0k
    labels=true
    sort=false
    legend=false
    seriesColors={{High: '#b91c1c', Medium: '#94a3b8', Low: '#cbd5e1'}}
    title="Most renewing ARR is healthy; the high-risk slice is small but urgent"
    subtitle="ARR of contracts renewing in the next 90 days, by risk band"
/>

<Dropdown data={risk_options} name=risk value=renewal_risk title="Risk band">
    <DropdownOption value="%" valueLabel="All" />
</Dropdown>

<DataTable data={risk_list} link=client_link rows=25 search=true>
    <Column id=merchant_name title="Merchant" />
    <Column id=renewal_risk title="Risk" />
    <Column id=health_score title="Health" />
    <Column id=next_renewal_date title="Renews" />
    <Column id=arr_up_for_renewal title="ARR" fmt=usd0 />
    <Column id=primary_risk_driver title="Main driver" />
    <Column id=recommended_action title="Next step" />
    <Column id=account_manager title="Owner" />
</DataTable>
