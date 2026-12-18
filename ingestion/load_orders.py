"""Script 1: load amazon_delivery.csv into raw.delivery_orders, unchanged.

Every column is stored as text (all_varchar) so nothing is cast, trimmed or
cleaned here. Cleaning happens later in dbt staging (Phase 3).

Idempotent: the table is rebuilt from the CSV on every run, so running it
twice gives the same row count (no duplicates).

Usage (from the repo root):
    python ingestion/load_orders.py
"""
import argparse
import csv
import logging
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "data" / "raw" / "amazon_delivery.csv"
DEFAULT_DB = ROOT / "data" / "dev.duckdb"

log = logging.getLogger("load_orders")


def count_source_rows(csv_path: Path) -> int:
    """Count data rows with the csv module (handles quoted commas and newlines)."""
    with open(csv_path, newline="", encoding="utf-8") as f:
        return sum(1 for _ in csv.reader(f)) - 1  # minus the header row


def load_orders(csv_path: Path, db_path: Path) -> int:
    """Rebuild raw.delivery_orders from the CSV and return its row count."""
    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS raw")
        con.execute(
            """
            CREATE OR REPLACE TABLE raw.delivery_orders AS
            SELECT * FROM read_csv(?, header = true, all_varchar = true)
            """,
            [str(csv_path)],
        )
        return con.execute("SELECT COUNT(*) FROM raw.delivery_orders").fetchone()[0]
    finally:
        con.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Load delivery orders CSV into the raw layer.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if not args.csv.exists():
        log.error("CSV not found: %s", args.csv)
        return 1
    args.db.parent.mkdir(parents=True, exist_ok=True)

    source_rows = count_source_rows(args.csv)
    loaded_rows = load_orders(args.csv, args.db)
    log.info("source rows=%s | raw.delivery_orders rows=%s", source_rows, loaded_rows)
    if source_rows != loaded_rows:
        log.error("Row count mismatch: source=%s raw=%s", source_rows, loaded_rows)
        return 1
    log.info("OK: counts match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
