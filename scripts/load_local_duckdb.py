"""Load data/raw/*.parquet into data/loyaltylens.duckdb as schema `bronze`.

Mirrors what src/ingest/load_bronze.py does on Databricks, so the dbt project
can be developed and tested locally (and in CI) without a warehouse.
"""

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "loyaltylens.duckdb"


def main() -> None:
    con = duckdb.connect(str(DB))
    con.execute("create schema if not exists bronze")
    for path in sorted(RAW.glob("*.parquet")):
        table = path.stem
        con.execute(
            f"create or replace table bronze.{table} as "
            f"select *, now() as _ingested_at from read_parquet('{path.as_posix()}')"
        )
        n = con.execute(f"select count(*) from bronze.{table}").fetchone()[0]
        print(f"  bronze.{table}: {n:,} rows")
    con.close()


if __name__ == "__main__":
    main()
