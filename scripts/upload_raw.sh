#!/usr/bin/env bash
# One-time setup + upload of raw Parquet extracts to a Unity Catalog volume.
# Requires the Databricks CLI authenticated against your Free Edition workspace.
set -euo pipefail
CATALOG="${LOYALTYLENS_CATALOG:-loyaltylens}"

databricks schemas create raw "$CATALOG" 2>/dev/null || true
databricks volumes create "$CATALOG" raw landing MANAGED 2>/dev/null || true

for f in data/raw/*.parquet; do
  databricks fs cp --overwrite "$f" "dbfs:/Volumes/$CATALOG/raw/landing/$(basename "$f")"
done
echo "Uploaded raw extracts to /Volumes/$CATALOG/raw/landing/"
