# Proofs

Screenshots from the first end-to-end run on 2026-11-30 (Databricks Free Edition, Salesforce Developer Edition).
Personal email addresses are blurred.

| # | What it shows | File |
|---|---|---|
| 1 | Lakeflow Job: ingest_bronze → dbt_build → reverse_etl_salesforce, all succeeded | [01-databricks-job-run.jpg](01-databricks-job-run.jpg) |
| 2 | Gold table in Unity Catalog with its documented description | [02-unity-catalog-gold-table.jpg](02-unity-catalog-gold-table.jpg) |
| 3 | Unity Catalog lineage: silver + dim → mart_merchant_health → mart_renewal_risk | [03-unity-catalog-lineage.jpg](03-unity-catalog-lineage.jpg) |
| 4 | dbt build on Databricks: 15 models, 34 tests, PASS=50 ERROR=0 | [04-dbt-build-50-tests-pass.jpg](04-dbt-build-50-tests-pass.jpg) |
| 5 | Reverse ETL: 336 accounts upserted to Salesforce, 0 failed | [05-reverse-etl-336-accounts.jpg](05-reverse-etl-336-accounts.jpg) |
| 6 | Salesforce Account (Harris Bistro) with health score, tier, driver, MRR, renewal date | [06-salesforce-account-at-risk.jpg](06-salesforce-account-at-risk.jpg) |
| 7 | Dashboard home: ARR, NRR, GRR, ARR at risk, retention trend | [07-dashboard-home-kpis.jpg](07-dashboard-home-kpis.jpg) |
| 8 | Renewal Risk table ranked by health score with next step | [08-dashboard-renewal-risk.jpg](08-dashboard-renewal-risk.jpg) |
| 9 | First-renewal churn rises with time-to-value | [09-dashboard-ttv-churn.jpg](09-dashboard-ttv-churn.jpg) |
| 10 | First-renewal churn by plan and POS setup | [10-dashboard-segment-churn.jpg](10-dashboard-segment-churn.jpg) |
| 11 | Client 360 for the same at-risk account as in Salesforce | [11-dashboard-client-360.jpg](11-dashboard-client-360.jpg) |
