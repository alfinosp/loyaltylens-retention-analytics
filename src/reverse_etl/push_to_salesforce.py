"""Reverse ETL: push health score and renewal risk onto Salesforce Accounts.

Upserts Account records keyed on the external ID LoyaltyLens_Merchant_Id__c
(see docs/salesforce_setup.md for the custom fields). Dry run by default.

  # local test against the exported gold Parquet, no Salesforce call
  python src/reverse_etl/push_to_salesforce.py --from-parquet data/gold/mart_merchant_health.parquet

  # real push (credentials from env vars or the Databricks secret scope "loyaltylens")
  python src/reverse_etl/push_to_salesforce.py --apply

Auth: OAuth 2.0 client credentials flow through a Salesforce External Client App
(no user password stored). Secrets: SF_DOMAIN (My Domain host without
".salesforce.com", e.g. "yourorg-dev-ed.develop.my"), SF_CLIENT_ID, SF_CLIENT_SECRET.
Username/password login is not used: new orgs have SOAP login() disabled.
"""

from __future__ import annotations

import argparse
import math
import os
from datetime import UTC, datetime

import pandas as pd

EXTERNAL_ID = "LoyaltyLens_Merchant_Id__c"


def load_health(args) -> pd.DataFrame:
    if args.from_parquet:
        return pd.read_parquet(args.from_parquet)
    from pyspark.sql import SparkSession

    spark = SparkSession.builder.getOrCreate()
    return spark.table(f"{args.catalog}.gold.mart_merchant_health").toPandas()


def secret(key: str) -> str:
    # strip(): values pasted into a terminal on Windows often carry a stray space or newline
    if key in os.environ:
        return os.environ[key].strip()
    try:  # running as a Databricks job
        from databricks.sdk.runtime import dbutils

        return dbutils.secrets.get(scope="loyaltylens", key=key).strip()
    except Exception as exc:
        raise SystemExit(f"Missing credential {key}: set the env var or the Databricks secret") from exc


def to_records(df: pd.DataFrame) -> list[dict]:
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    records = []
    for row in df.itertuples(index=False):
        renewal = row.next_renewal_date
        records.append({
            EXTERNAL_ID: row.merchant_id,
            "Name": row.merchant_name,
            "Health_Score__c": int(row.health_score),
            "Health_Tier__c": row.health_tier,
            "Primary_Risk_Driver__c": row.primary_risk_driver,
            "MRR__c": None if row.current_mrr is None or math.isnan(float(row.current_mrr)) else float(row.current_mrr),
            "Next_Renewal_Date__c": pd.Timestamp(renewal).date().isoformat() if pd.notna(renewal) else None,
            "LoyaltyLens_Synced_At__c": now,
        })
    return records


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default="loyaltylens")
    ap.add_argument("--from-parquet", help="read the health mart from a local Parquet file")
    ap.add_argument("--apply", action="store_true", help="actually write to Salesforce")
    args = ap.parse_args()

    records = to_records(load_health(args))
    print(f"{len(records)} accounts prepared")
    if not args.apply:
        for r in records[:3]:
            print("  dry run:", r)
        print("Dry run only. Pass --apply to upsert into Salesforce.")
        return

    from simple_salesforce import Salesforce

    sf = Salesforce(domain=secret("SF_DOMAIN"), consumer_key=secret("SF_CLIENT_ID"),
                    consumer_secret=secret("SF_CLIENT_SECRET"))
    results = sf.bulk.Account.upsert(records, EXTERNAL_ID, batch_size=200)
    failed = [r for r in results if not r.get("success")]
    print(f"upserted {len(results) - len(failed)} accounts, {len(failed)} failed")
    if failed:
        for r in failed[:10]:
            print("  error:", r.get("errors"))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
