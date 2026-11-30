"""Export gold tables to Parquet (data/gold/) and CSV for the Evidence site.

  python scripts/export_gold.py --source local        # from data/loyaltylens.duckdb
  python scripts/export_gold.py --source databricks   # from the Databricks SQL warehouse

Databricks mode needs DATABRICKS_HOST, DATABRICKS_HTTP_PATH, DATABRICKS_TOKEN
(and optionally LOYALTYLENS_CATALOG, default "loyaltylens").

The site only ever reads these exported files, so every number on alfinosp.pro
comes from the pipeline. Nothing is typed in by hand.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GOLD_DIR = ROOT / "data" / "gold"
SITE_SOURCE_DIR = ROOT / "site" / "sources" / "loyaltylens"

TABLES = [
    "dim_merchants",
    "fct_mrr_movements",
    "mart_retention_monthly",
    "mart_merchant_health",
    "mart_renewal_risk",
    "mart_ttv_cohorts",
    "mart_merchant_monthly",
    "metric_definitions",
]


def read_local(table: str) -> pd.DataFrame:
    import duckdb

    with duckdb.connect(str(ROOT / "data" / "loyaltylens.duckdb"), read_only=True) as con:
        return con.sql(f"select * from gold.{table}").df()


def read_databricks(table: str) -> pd.DataFrame:
    from databricks import sql

    catalog = os.environ.get("LOYALTYLENS_CATALOG", "loyaltylens")
    with sql.connect(
        server_hostname=os.environ["DATABRICKS_HOST"].replace("https://", ""),
        http_path=os.environ["DATABRICKS_HTTP_PATH"],
        access_token=os.environ["DATABRICKS_TOKEN"],
    ) as conn, conn.cursor() as cur:
        cur.execute(f"select * from {catalog}.gold.{table}")
        return cur.fetchall_arrow().to_pandas()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["local", "databricks"], default="local")
    args = ap.parse_args()
    reader = read_local if args.source == "local" else read_databricks

    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    SITE_SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    for table in TABLES:
        df = reader(table)
        # Decimal columns -> float so Parquet/CSV consumers don't trip over precision types
        for col in df.columns:
            if df[col].dtype == object and len(df) and type(df[col].dropna().iloc[0]).__name__ == "Decimal":
                df[col] = df[col].astype(float)
        df.to_parquet(GOLD_DIR / f"{table}.parquet", index=False)
        df.to_csv(SITE_SOURCE_DIR / f"{table}.csv", index=False)
        print(f"  {table}: {len(df):,} rows")


if __name__ == "__main__":
    main()
