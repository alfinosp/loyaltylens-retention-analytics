"""Run the whole pipeline locally on DuckDB: generate -> bronze -> dbt build -> export.

  python scripts/run_local_pipeline.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
DBT = str(Path(PY).with_name("dbt.exe" if sys.platform == "win32" else "dbt"))

STEPS = [
    ([PY, "generator/generate_loyaltyco.py"], ROOT),
    ([PY, "scripts/load_local_duckdb.py"], ROOT),
    ([DBT, "build", "--profiles-dir", ".", "--target", "local"], ROOT / "dbt"),
    ([PY, "scripts/export_gold.py", "--source", "local"], ROOT),
]

for cmd, cwd in STEPS:
    print(f"\n>>> {' '.join(Path(c).name if i == 0 else c for i, c in enumerate(cmd))}")
    subprocess.run(cmd, cwd=cwd, check=True)
print("\nDone. Start the site with:  cd site && npm run sources && npm run dev")
