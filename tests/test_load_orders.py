import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
import load_orders  # noqa: E402

CSV_TEXT = (
    "Order_ID,Weather,Traffic,Note\n"
    "A1,Sunny,High ,\"has, comma\"\n"
    "A2,NaN,NaN ,plain\n"
    "A3,Fog,Low ,plain\n"
)


def make_csv(tmp_path):
    p = tmp_path / "orders.csv"
    p.write_text(CSV_TEXT, encoding="utf-8")
    return p


def test_count_source_rows_handles_quoted_comma(tmp_path):
    assert load_orders.count_source_rows(make_csv(tmp_path)) == 3


def test_load_keeps_values_unchanged(tmp_path):
    db = tmp_path / "t.duckdb"
    load_orders.load_orders(make_csv(tmp_path), db)
    con = duckdb.connect(str(db))
    rows = dict(con.execute("SELECT Order_ID, Traffic FROM raw.delivery_orders").fetchall())
    con.close()
    assert rows["A1"] == "High "      # trailing space kept
    assert rows["A2"] == "NaN "       # literal text kept, not turned into NULL


def test_load_is_idempotent(tmp_path):
    db = tmp_path / "t.duckdb"
    csv_path = make_csv(tmp_path)
    first = load_orders.load_orders(csv_path, db)
    second = load_orders.load_orders(csv_path, db)
    assert first == second == 3
