import sys
from datetime import datetime
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
import backfill_weather  # noqa: E402
import common  # noqa: E402
import load_orders  # noqa: E402
import pull_forecast  # noqa: E402

ORDERS_CSV = (
    "Order_ID,Store_Latitude,Store_Longitude,Drop_Latitude,Drop_Longitude,Order_Date\n"
    "1,26.90,75.79,26.95,75.85,2022-02-11\n"
    "2,26.91,75.80,26.96,75.86,2022-03-01\n"      # same 0.5-degree cell as order 1
    "3,12.97,77.59,13.02,77.64,2022-04-06\n"      # second cell
    "4,0.0,0.0,0.05,0.05,2022-03-15\n"            # invalid coordinates: must be skipped
)


class FakeResponse:
    status_code = 200

    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


class FakeSession:
    """Stands in for requests.Session: returns 3 fixed hours and records each call."""

    def __init__(self):
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params))
        return FakeResponse({
            "latitude": params["latitude"] + 0.01, "longitude": params["longitude"] - 0.01,
            "hourly": {
                "time": ["2022-02-11T00:00", "2022-02-11T01:00", "2022-02-11T02:00"],
                "temperature_2m": [20.0, 19.5, 19.0],
                "precipitation": [0.0, 0.2, 1.4],
                "rain": [0.0, 0.2, 1.4],
                "weather_code": [0, 61, 63],
                "visibility": [24000.0, 20000.0, 8000.0],
                "cloud_cover": [10, 80, 100],
                "wind_speed_10m": [5.0, 6.0, 9.0],
                "wind_gusts_10m": [9.0, 12.0, 20.0],
            },
        })


def make_db(tmp_path):
    csv_path = tmp_path / "orders.csv"
    csv_path.write_text(ORDERS_CSV, encoding="utf-8")
    db = tmp_path / "t.duckdb"
    load_orders.load_orders(csv_path, db)
    return db


def test_cells_skip_invalid_and_dedupe(tmp_path):
    con = duckdb.connect(str(make_db(tmp_path)))
    assert common.get_cells(con) == [(13.0, 77.5), (27.0, 76.0)]
    assert common.get_order_date_range(con) == ("2022-02-11", "2022-04-06")
    con.close()


def test_backfill_is_idempotent_and_uses_order_dates(tmp_path):
    db = make_db(tmp_path)
    session = FakeSession()
    first = backfill_weather.run(db, session=session, delay=0)
    second = backfill_weather.run(db, session=session, delay=0)
    assert first == second == 2 * 3              # 2 cells x 3 hours, unchanged after re-run
    url, params = session.calls[0]
    assert url == common.HISTORICAL_URL
    assert (params["start_date"], params["end_date"]) == ("2022-02-11", "2022-04-06")


def test_forecast_same_day_replaces_new_day_adds(tmp_path):
    db = make_db(tmp_path)
    session = FakeSession()
    day1 = datetime(2026, 12, 16, 6, 0)
    a = pull_forecast.run(db, session=session, delay=0, now=day1)
    b = pull_forecast.run(db, session=session, delay=0, now=day1.replace(hour=18))
    assert a == b == 6                            # same load_date: replaced, not duplicated
    c = pull_forecast.run(db, session=session, delay=0, now=datetime(2026, 12, 17, 6, 0))
    assert c == 12                                # new load_date: new snapshot added
    assert session.calls[-1][1]["forecast_days"] == 7
