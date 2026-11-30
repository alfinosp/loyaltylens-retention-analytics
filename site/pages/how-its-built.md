---
title: How It's Built
description: Architecture, tooling and engineering practices behind LoyaltyLens.
---

## Architecture

1. **Generate**: Python + Faker write synthetic source extracts (CRM, contracts, billing, gift card activity, portal sessions, support tickets) as Parquet.
2. **Land**: the files are uploaded to a Unity Catalog volume in Databricks Free Edition.
3. **Orchestrate**: one Lakeflow Job on serverless compute runs three tasks:
   - `ingest_bronze`: PySpark loads the files into Delta tables in `loyaltylens.bronze`
   - `dbt_build`: dbt-databricks builds `loyaltylens.silver` (views) and `loyaltylens.gold` (tables) and runs every test
   - `reverse_etl`: simple-salesforce writes health score and renewal fields onto Salesforce Accounts
4. **Publish**: gold tables are exported and this Evidence.dev site is rebuilt on Vercel.

## Layers

| Layer | What lives there |
|---|---|
| **Bronze** | Raw extracts as Delta tables: merchants (CRM), contracts, invoices (billing), daily gift card activity, portal sessions, support tickets. Ingestion timestamp and source file columns added. |
| **Silver** | Typed, renamed staging views, plus intermediate models: a complete merchant x month MRR grid and trailing-window behaviour features. |
| **Gold** | `fct_mrr_movements`, `mart_retention_monthly` (GRR/NRR), `dim_merchants`, `mart_merchant_health`, `mart_renewal_risk`, `mart_ttv_cohorts`, `mart_merchant_monthly`. |

## Engineering practices

- **Tests on every build.** dbt checks uniqueness, accepted values and relationships, plus business rules (one invoice per merchant-month; GRR can never exceed NRR or 100%).
- **Runs anywhere.** Cross-database macros let the same models run on Databricks in production and on DuckDB locally and in CI, so every pull request rebuilds the whole pipeline.
- **CI/CD.** GitHub Actions builds and tests on each PR, and deploys the Databricks job as an Asset Bundle on merge to `main`.
- **Documented for humans and AI.** Model and column descriptions are written to Unity Catalog as comments.
- **Honest validation.** The generator keeps a hidden ground-truth file of renewal outcomes that never enters the warehouse, used only to check how well the health score predicts churn.
- **AI-assisted development.** Built with Claude Code connected to Databricks through MCP; prompts and decisions are written up in the repository.

## Salesforce

The last task of the job upserts every active merchant onto a Salesforce Account, matched on the external ID
`LoyaltyLens_Merchant_Id__c`, using the Bulk API. Account managers see health score, tier, main risk driver,
MRR and next renewal date on the record they already work in, refreshed on every run.

Authentication uses the OAuth 2.0 client credentials flow through a Salesforce External Client App, scoped to `api`.
No user password is stored anywhere in the pipeline; the client ID and secret live in a Databricks secret scope.

![Salesforce Account record showing the health fields written by the LoyaltyLens pipeline](/img/salesforce-account-health.jpg)

*An at-risk account in the Salesforce Developer Edition org after a pipeline run.*
