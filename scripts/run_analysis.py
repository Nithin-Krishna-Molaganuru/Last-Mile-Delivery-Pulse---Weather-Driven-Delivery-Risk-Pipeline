"""Run the Phase 5 queries against the marts and print every result.

Read-only. Also saves the output to docs/phase5_results.txt so it can be pasted or committed.
Run from the repo root after `dbt build`:
    python scripts/run_analysis.py
"""
import re
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SQL_FILE = ROOT / "dbt_project" / "analyses" / "phase5_queries.sql"
OUT_FILE = ROOT / "docs" / "phase5_results.txt"
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 30)
pd.set_option("display.max_rows", 200)

con = duckdb.connect(str(ROOT / "data" / "dev.duckdb"), read_only=True)
text = SQL_FILE.read_text(encoding="utf-8")
blocks = re.split(r"(?m)^-- (?=Q\d)", text)[1:]   # each block starts with "Q.. title"

lines = []
results = {}
for block in blocks:
    title, _, sql = block.partition("\n")
    df = con.execute(sql.strip().rstrip(";")).df()
    results[title.split()[0]] = df
    lines += [f"\n=== {title} ===", df.to_string(index=False)]

# Reconciliation (BR-09 groundwork): band totals must equal the fact table totals
fact = con.execute("select count(*), sum(delivery_time_min) from marts.fact_deliveries").fetchone()
q2 = results["Q2"]
ok = int(q2["n"].sum()) == fact[0] and int(q2["total_min"].sum()) == fact[1]
lines.append(f"\nRECONCILIATION: Q2 orders {int(q2['n'].sum())} vs fact {fact[0]}; "
             f"minutes {int(q2['total_min'].sum())} vs fact {fact[1]} -> {'OK' if ok else 'MISMATCH'}")

output = "\n".join(lines)
print(output)
OUT_FILE.parent.mkdir(exist_ok=True)
OUT_FILE.write_text(output, encoding="utf-8")
