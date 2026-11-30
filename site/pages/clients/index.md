---
title: Client 360
description: Health score and trends for every active merchant.
---

```sql clients
select
    merchant_name,
    '/clients/' || merchant_id  as client_link,
    plan_tier,
    industry,
    health_score,
    health_tier,
    current_mrr,
    next_renewal_date,
    account_manager
from loyaltylens.mart_merchant_health
order by health_score asc
```

The account manager's view. Pick a merchant to see its revenue, gift card activity, portal usage and support history.

<DataTable data={clients} link=client_link rows=25 search=true>
    <Column id=merchant_name title="Merchant" />
    <Column id=plan_tier title="Plan" />
    <Column id=industry title="Industry" />
    <Column id=health_score title="Health" />
    <Column id=health_tier title="Tier" />
    <Column id=current_mrr title="MRR" fmt=usd0 />
    <Column id=next_renewal_date title="Renews" />
    <Column id=account_manager title="Owner" />
</DataTable>
