"""Script 3: 7-day hourly forecast for every store grid cell, stamped with the load time.

Writes raw.weather_forecast_hourly. Each day's pull is kept as its own snapshot:
primary key = (cell_lat, cell_lon, time, load_date). Running twice on the same day replaces
that day's rows (no duplicates); a run on a new day adds a new snapshot.

Usage (from the repo root):
    python ingestion/pull_forecast.py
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

log = logging.getLogger("pull_forecast")
TABLE = "raw.weather_forecast_hourly"

DDL = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    cell_lat DOUBLE, cell_lon DOUBLE, grid_lat DOUBLE, grid_lon DOUBLE, time VARCHAR,
    {common.VARIABLE_COLUMNS_SQL},
    load_date DATE, loaded_at TIMESTAMP,
    PRIMARY KEY (cell_lat, cell_lon, time, load_date)
)
"""


def run(db_path: Path, session=None, delay: float = 1.0, now: datetime = None) -> int:
    """Fetch and store the forecast for all cells. Returns the table row count afterwards."""
    session = session or common.make_session()
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS raw")
        con.execute(DDL)
        cells = common.get_cells(con)
        log.info("cells=%s | load_date=%s", len(cells), now.date())
        for i, (lat, lon) in enumerate(cells, start=1):
            params = {
                "latitude": lat, "longitude": lon,
                "hourly": ",".join(common.HOURLY_VARIABLES),
                "forecast_days": 7,
                "timezone": common.TIMEZONE,
            }
            payload = common.fetch_json(session, common.FORECAST_URL, params)
            df = common.hourly_frame(lat, lon, payload)
            df["load_date"] = now.date()
            df["loaded_at"] = now
            common.upsert(con, TABLE, df)
            log.info("cell %s/%s (%s, %s): %s hourly rows", i, len(cells), lat, lon, len(df))
            time.sleep(delay)
        return con.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0]
    finally:
        con.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Pull the 7-day weather forecast.")
    parser.add_argument("--db", type=Path, default=common.DEFAULT_DB)
    parser.add_argument("--delay", type=float, default=1.0, help="seconds between API calls")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    total = run(args.db, delay=args.delay)
    log.info("DONE: %s rows in %s", total, TABLE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
