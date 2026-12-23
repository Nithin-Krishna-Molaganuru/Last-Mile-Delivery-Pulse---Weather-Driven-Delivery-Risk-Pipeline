"""Script 2b: load the FROZEN 2022 historical weather snapshot into raw.weather_hourly_historical.

Why: Open-Meteo's historical-forecast values for 2022 can change slightly between pulls (a later pull
had 885 hours at 38 C or above, an earlier one 839). Reloading the same committed file every run makes
the results reproducible. `backfill_weather.py` is still the way to create a NEW snapshot.

Idempotent: the table is dropped and rebuilt from the file, so a second run gives the same rows.
Usage (from the repo root):
    python ingestion/load_weather_snapshot.py
Weather data by Open-Meteo.com (CC BY 4.0).
"""
import argparse
import logging
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backfill_weather  # noqa: E402
import common  # noqa: E402
import load_orders  # noqa: E402

log = logging.getLogger("load_weather_snapshot")
DEFAULT_SNAPSHOT = common.ROOT / "data" / "raw" / "weather_hourly_historical_snapshot.csv"
TYPES = {
    "cell_lat": "DOUBLE", "cell_lon": "DOUBLE", "grid_lat": "DOUBLE", "grid_lon": "DOUBLE",
    "time": "VARCHAR",
    **{v: "DOUBLE" for v in common.HOURLY_VARIABLES},
    "source": "VARCHAR", "loaded_at": "TIMESTAMP",
}


def load_snapshot(csv_path: Path, db_path: Path) -> int:
    """Rebuild raw.weather_hourly_historical from the snapshot file and return its row count."""
    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS raw")
        con.execute(f"DROP TABLE IF EXISTS {backfill_weather.TABLE}")
        con.execute(backfill_weather.DDL)
        con.execute(
            f"INSERT INTO {backfill_weather.TABLE} BY NAME "
            f"SELECT * FROM read_csv(?, header = true, types = {TYPES!r})",
            [str(csv_path)],
        )
        return con.execute(f"SELECT COUNT(*) FROM {backfill_weather.TABLE}").fetchall()[0][0]
    finally:
        con.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Load the frozen historical weather snapshot.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_SNAPSHOT)
    parser.add_argument("--db", type=Path, default=common.DEFAULT_DB)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if not args.csv.exists():
        log.error("Snapshot not found: %s", args.csv)
        return 1
    args.db.parent.mkdir(parents=True, exist_ok=True)
    source_rows = load_orders.count_source_rows(args.csv)
    loaded_rows = load_snapshot(args.csv, args.db)
    log.info("snapshot rows=%s | raw.weather_hourly_historical rows=%s", source_rows, loaded_rows)
    if source_rows != loaded_rows:
        log.error("Row count mismatch")
        return 1
    log.info("OK: counts match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
