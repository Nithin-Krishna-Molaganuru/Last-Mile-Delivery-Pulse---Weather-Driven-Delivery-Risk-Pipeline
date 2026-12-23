import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingestion"))
sys.path.insert(0, str(ROOT / "scripts"))
import backfill_weather  # noqa: E402
import export_weather_snapshot as export  # noqa: E402
import load_weather_snapshot as snap  # noqa: E402
from test_weather_ingestion import FakeSession, make_db  # noqa: E402


def make_snapshot(tmp_path):
    db = make_db(tmp_path)
    backfill_weather.run(db, session=FakeSession(), delay=0)       # 2 cells x 3 hours
    csv_path = tmp_path / "snapshot.csv"
    info = export.export_snapshot(db, csv_path)
    return db, csv_path, info


def test_export_reports_rows_and_hot_hours(tmp_path):
    _, _, info = make_snapshot(tmp_path)
    assert info["rows"] == 6 and info["hours_38c_or_more"] == 0


def test_snapshot_round_trip_keeps_values_and_text_time(tmp_path):
    db, csv_path, _ = make_snapshot(tmp_path)
    new_db = tmp_path / "fresh.duckdb"
    assert snap.load_snapshot(csv_path, new_db) == 6
    old = duckdb.connect(str(db), read_only=True).execute(
        "SELECT * FROM raw.weather_hourly_historical ORDER BY cell_lat, cell_lon, time").fetchall()
    new = duckdb.connect(str(new_db), read_only=True).execute(
        "SELECT * FROM raw.weather_hourly_historical ORDER BY cell_lat, cell_lon, time").fetchall()
    assert old == new                      # identical rows, including the text time and loaded_at
    assert isinstance(new[0][4], str) and "T" in new[0][4]


def test_snapshot_load_is_idempotent(tmp_path):
    _, csv_path, _ = make_snapshot(tmp_path)
    new_db = tmp_path / "fresh.duckdb"
    assert snap.load_snapshot(csv_path, new_db) == snap.load_snapshot(csv_path, new_db) == 6
