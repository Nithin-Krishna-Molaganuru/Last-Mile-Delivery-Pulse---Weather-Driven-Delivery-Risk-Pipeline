"""Export the current raw.weather_hourly_historical table to the committed snapshot CSV (run once).

Run it BEFORE re-running backfill_weather.py, on the machine whose weather data you want to freeze.
From the repo root:
    python scripts/export_weather_snapshot.py
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "dev.duckdb"
OUT = ROOT / "data" / "raw" / "weather_hourly_historical_snapshot.csv"


def export_snapshot(db_path: Path, out_path: Path) -> dict:
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        rows, first, last, hot = con.execute(
            "SELECT COUNT(*), MIN(loaded_at), MAX(loaded_at), "
            "COUNT(*) FILTER (WHERE temperature_2m >= 38) FROM raw.weather_hourly_historical"
        ).fetchall()[0]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        con.execute(
            "COPY (SELECT * FROM raw.weather_hourly_historical ORDER BY cell_lat, cell_lon, time) "
            f"TO '{out_path.as_posix()}' (FORMAT CSV, HEADER)"
        )
    finally:
        con.close()
    return {"rows": rows, "first_loaded_at": first, "last_loaded_at": last, "hours_38c_or_more": hot}


if __name__ == "__main__":
    info = export_snapshot(DB, OUT)
    print(info)
    print("written:", OUT)
    sys.exit(0 if info["rows"] == 38280 else 1)
