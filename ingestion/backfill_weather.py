"""Script 2: historical hourly weather for every store grid cell and the order date range.

Writes raw.weather_hourly_historical. Primary key = (cell_lat, cell_lon, time), and rows are
inserted with "replace on conflict", so re-running never creates duplicates.

Usage (from the repo root):
    python ingestion/backfill_weather.py
Weather data by Open-Meteo.com (CC BY 4.0).
"""
import argparse
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

log = logging.getLogger("backfill_weather")
TABLE = "raw.weather_hourly_historical"

DDL = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    cell_lat DOUBLE, cell_lon DOUBLE, grid_lat DOUBLE, grid_lon DOUBLE, time VARCHAR,
    {common.VARIABLE_COLUMNS_SQL},
    source VARCHAR, loaded_at TIMESTAMP,
    PRIMARY KEY (cell_lat, cell_lon, time)
)
"""


def run(db_path: Path, session=None, delay: float = 1.0) -> int:
    """Fetch and store weather for all cells. Returns the table row count afterwards."""
    session = session or common.make_session()
    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS raw")
        con.execute(DDL)
        cells = common.get_cells(con)
        start, end = common.get_order_date_range(con)
        log.info("cells=%s | date range %s to %s", len(cells), start, end)
        for i, (lat, lon) in enumerate(cells, start=1):
            params = {
                "latitude": lat, "longitude": lon,
                "start_date": start, "end_date": end,
                "hourly": ",".join(common.HOURLY_VARIABLES),
                "timezone": common.TIMEZONE,
            }
            payload = common.fetch_json(session, common.HISTORICAL_URL, params)
            df = common.hourly_frame(lat, lon, payload)
            df["source"] = "open-meteo historical-forecast"
            df["loaded_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
            common.upsert(con, TABLE, df)
            log.info("cell %s/%s (%s, %s): %s hourly rows", i, len(cells), lat, lon, len(df))
            time.sleep(delay)  # polite request rate
        return con.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0]
    finally:
        con.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Backfill historical hourly weather.")
    parser.add_argument("--db", type=Path, default=common.DEFAULT_DB)
    parser.add_argument("--delay", type=float, default=1.0, help="seconds between API calls")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    total = run(args.db, delay=args.delay)
    log.info("DONE: %s rows in %s", total, TABLE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
