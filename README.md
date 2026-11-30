# LoyaltyLens

**Customer retention analytics for a gift card & loyalty platform, from raw events to a health score inside Salesforce.**

![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![PySpark](https://img.shields.io/badge/PySpark-E25A1C?style=flat&logo=apachespark&logoColor=white)
![Databricks](https://img.shields.io/badge/Databricks-FF3621?style=flat&logo=databricks&logoColor=white)
![Delta Lake](https://img.shields.io/badge/Delta_Lake-00ADD4?style=flat&logo=delta&logoColor=white)
![Unity Catalog](https://img.shields.io/badge/Unity_Catalog-1B3139?style=flat&logo=databricks&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-FF694B?style=flat&logo=dbt&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-FFF000?style=flat&logo=duckdb&logoColor=black)
![Salesforce](https://img.shields.io/badge/Salesforce-00A1E0?style=flat&logo=salesforce&logoColor=white)
![Evidence](https://img.shields.io/badge/Evidence.dev-1E293B?style=flat&logo=markdown&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-000000?style=flat&logo=vercel&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=flat&logo=githubactions&logoColor=white)

> **LoyaltyCo is fictional and all data is synthetic**, generated with planted churn patterns.
> The pipeline, models, tests and Salesforce sync are real, and every number below is produced by the pipeline, not typed by hand.

---

## Background

LoyaltyCo sells gift card and loyalty programs to 400 merchants (restaurants, cafes, salons, gyms, retailers) on annual contracts.
Revenue depends on renewals, but the signals that predict churn are scattered: billing in one place, product usage in another, support tickets in a third, and account managers work in Salesforce without seeing any of it.

Four stakeholders each need a different answer:

| Stakeholder | Question |
|---|---|
| VP Customer Success | Which renewals in the next 90 days are at risk, and why? |
| CFO | What is our retention (GRR / NRR), and what drives it? |
| Account Managers | How healthy is each of my accounts, without leaving Salesforce? |
| Head of Data | Is the data documented, tested and ready for AI / ML use? |

## Architecture

```mermaid
flowchart LR
    A["Synthetic generator<br/>Python + Faker"] -->|Parquet| B["Unity Catalog Volume<br/>raw/landing"]
    B -->|PySpark| C["Bronze<br/>Delta tables"]
    C -->|dbt| D["Silver<br/>staging + intermediate"]
    D -->|dbt| E["Gold<br/>marts + metric definitions"]
    E -->|"Reverse ETL<br/>Bulk API upsert"| F["Salesforce<br/>Account health fields"]
    E -->|CSV export| G["Evidence.dev dashboard<br/>on Vercel"]

    subgraph Databricks["Databricks Lakeflow Job (Asset Bundle)"]
        C
        D
        E
    end
```

| Layer | Tooling | What happens |
|---|---|---|
| Source | Python, Faker, NumPy | 400 merchants, contracts, invoices, daily activity, portal sessions, support tickets. Churn is driven by hidden risk factors; the ground truth is kept out of the warehouse for back-testing. |
| Ingest | PySpark, Delta Lake | Raw Parquet from a Unity Catalog Volume lands in `bronze` with ingestion metadata. |
| Transform | dbt-databricks | `staging` → `intermediate` → `marts` in `silver` / `gold`. Column docs are persisted to Unity Catalog. |
| Orchestration | Lakeflow Jobs, Asset Bundles | One job: `ingest_bronze` → `dbt_build` → `reverse_etl_salesforce`, deployed as code. |
| Activation | simple-salesforce, OAuth 2.0 client credentials | Health score, tier, risk driver, MRR and renewal date upserted on an external ID. |
| Presentation | Evidence.dev, Vercel | Static dashboard built from the gold exports. |
| Quality | dbt tests, GitHub Actions, DuckDB | CI runs the full pipeline on DuckDB and builds the site on every push. |

The same dbt project runs on **Databricks** and on **DuckDB** through cross-database macros, so the whole pipeline can be reproduced on a laptop with no cloud account.

## Solution

**Retention metrics (CFO).** `fct_mrr_movements` classifies every merchant-month into new, expansion, contraction, churn or flat. `mart_retention_monthly` rolls this up into MRR / ARR, logo churn and trailing-12-month **NRR** and **GRR**.

**Health score (Account Managers).** `mart_merchant_health` scores every active merchant from 0 to 100:

| Component | Weight | Signal |
|---|---|---|
| Usage | 35% | Gift card sales in the last 30 days vs the merchant's own baseline (the 90 days before) |
| Engagement | 25% | Portal sessions in the last 30 days vs the same baseline |
| Support | 25% | Negative tickets and CSAT in the last 90 days, cancellation requests |
| Adoption | 15% | Time-to-value: days from signup to first gift card sale |

Tiers: **Healthy** ≥ 70, **Watch** ≥ 45, **At Risk** below 45. The weakest component becomes the **primary risk driver**.

**Renewal risk (VP Customer Success).** `mart_renewal_risk` lists every contract renewing in the next 90 days with a risk band, the ARR at stake and a recommended next step tied to the risk driver (for example *Escalate tickets, exec call* for support friction).

**Salesforce sync.** A Databricks task pushes the health fields onto the Account record, so account managers see the score where they already work.

**AI-ready data (Head of Data).** Every gold column is documented in dbt and visible in Unity Catalog; metric definitions ship as a seed table; lineage is tracked from bronze to gold.

## Results

Snapshot as of **1 November 2026** (latest complete month: October 2026).

### Business

| Metric | Value |
|---|---|
| Active merchants | 336 |
| ARR | $2.30M |
| NRR, trailing 12 months | 93.7% |
| GRR, trailing 12 months | 85.3% |
| Health tiers | 276 Healthy · 54 Watch · 6 At Risk |
| Contracts renewing in the next 90 days | 74 (6 High, 15 Medium, 53 Low risk) |
| ARR at risk (High + Medium) | $72.4k |

**Churn drivers recovered by the pipeline:**

- **Time-to-value.** First-renewal churn rises from **16%** for merchants who sell their first gift card within 14 days (n=93) to **34%** for those who take 46+ days (n=32).
- **Setup.** Manually set-up merchants churn at their first renewal at **32%** (n=106) vs **16%** for POS-integrated ones (n=133).

### Engineering

| Check | Result |
|---|---|
| dbt build on Databricks | 15 models, 34 tests, **PASS=50 ERROR=0** |
| Databricks vs local DuckDB run | Identical NRR, GRR, MRR, health tiers and risk bands |
| Reverse ETL to Salesforce | **336** accounts upserted, 0 failed |
| Unity Catalog | Table and column descriptions persisted, lineage bronze → gold |

### Proofs

| Databricks job | Salesforce Account |
|---|---|
| ![Lakeflow job run](docs/proofs/01-databricks-job-run.jpg) | ![Salesforce account with health fields](docs/proofs/06-salesforce-account-at-risk.jpg) |

All screenshots, with descriptions, are in [docs/proofs](docs/proofs/README.md).

## Conclusion

LoyaltyLens turns scattered billing, usage and support data into one retention view and puts the result where it is acted on: a renewal list for Customer Success, NRR / GRR for Finance, and a health score on the Salesforce Account for every account manager.

On this synthetic dataset the pipeline surfaces 21 at-risk renewals worth $72.4k ARR before their renewal date, and confirms the two levers worth investing in: **faster onboarding** (time-to-value) and **POS integration**.

**Limitations and next steps**

- The data is synthetic and the patterns are planted; the value shown is the method, not the findings.
- Health score weights are set by hand. The held-out ground truth (`data/ground_truth/`) is there to back-test them and to compare against a trained churn model.
- The dashboard is a static snapshot refreshed by re-exporting gold; a scheduled job run is the natural next step.
- Optional: land raw files in cloud storage and provision infrastructure with Terraform.

---

## Repository layout

```
generator/            synthetic data generator (planted churn patterns, held-out ground truth)
src/ingest/           Databricks task: raw Parquet -> bronze Delta
src/reverse_etl/      Databricks task: gold health score -> Salesforce Accounts
dbt/                  dbt project (staging -> intermediate -> marts), runs on Databricks or DuckDB
resources/            Lakeflow job definition (used by databricks.yml)
scripts/              local DuckDB loader, gold export, raw upload, one-shot local runner
site/                 Evidence.dev dashboard (reads CSV exports in site/sources/loyaltylens/)
docs/                 Salesforce setup notes and proof screenshots
.github/workflows/    CI (full pipeline on DuckDB + site build) and bundle deploy
```

## Run it locally (no cloud account needed)

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt       # Windows; use .venv/bin on macOS/Linux
.venv/Scripts/python scripts/run_local_pipeline.py  # generate -> bronze -> dbt build -> export
cd site && npm install && npm run sources && npm run dev
```

## Run it on Databricks Free Edition

1. Create the catalog `loyaltylens` (or set `LOYALTYLENS_CATALOG`) and note your SQL warehouse ID.
2. `bash scripts/upload_raw.sh` uploads `data/raw/*.parquet` to `/Volumes/loyaltylens/raw/landing/`.
3. `export BUNDLE_VAR_warehouse_id=<id>`, then `databricks bundle deploy` and `databricks bundle run loyaltylens_pipeline`.
   - The dbt task runs plain `dbt build`: Databricks generates its own profile (target `databricks_cluster`), so `--target` must not be passed.
   - On Windows Git Bash, set `MSYS_NO_PATHCONV=1` before `databricks api ...` calls, otherwise `/api/...` paths get rewritten.
4. Export gold for the dashboard: set `DATABRICKS_HOST`, `DATABRICKS_HTTP_PATH`, `DATABRICKS_TOKEN`, run
   `python scripts/export_gold.py --source databricks`, commit the CSVs and push. Vercel rebuilds.

Salesforce setup (custom fields, External Client App, secrets) is in [docs/salesforce_setup.md](docs/salesforce_setup.md).
