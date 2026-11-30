"""Databricks job task: land raw Parquet extracts as bronze Delta tables.

Reads /Volumes/<catalog>/raw/landing/<table>.parquet (uploaded with
scripts/upload_raw.sh) and overwrites <catalog>.bronze.<table>, adding
ingestion metadata columns. Runs on serverless compute (Databricks Free Edition).
"""

import argparse

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

TABLES = ["merchants", "contracts", "invoices", "daily_activity", "portal_sessions", "support_tickets"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default="loyaltylens")
    args = ap.parse_args()

    spark = SparkSession.builder.getOrCreate()
    spark.sql(f"create schema if not exists {args.catalog}.bronze")

    for table in TABLES:
        path = f"/Volumes/{args.catalog}/raw/landing/{table}.parquet"
        df = (
            spark.read.parquet(path)
            .withColumn("_ingested_at", F.current_timestamp())
            .withColumn("_source_file", F.col("_metadata.file_path"))
        )
        (df.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
           .saveAsTable(f"{args.catalog}.bronze.{table}"))
        print(f"{args.catalog}.bronze.{table}: {df.count():,} rows")


if __name__ == "__main__":
    main()
