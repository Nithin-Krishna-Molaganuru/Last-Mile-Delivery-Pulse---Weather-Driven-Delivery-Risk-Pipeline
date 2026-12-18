import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
import backfill_weather  # noqa: E402
import publish_to_bigquery as pub  # noqa: E402
import pull_forecast  # noqa: E402
from test_weather_ingestion import FakeSession, make_db  # noqa: E402


class FakeJob:
    def __init__(self, rows):
        self.output_rows = rows

    def result(self):
        return self


class FakeClient:
    """Stands in for bigquery.Client: records every call and counts the CSV rows it was sent."""

    def __init__(self, row_error=0):
        self.loads, self.tables, self.datasets, self.row_error = [], [], [], row_error

    def create_dataset(self, dataset, exists_ok=False):
        self.datasets.append((dataset.dataset_id, dataset.location))

    def create_table(self, table, exists_ok=False):
        self.tables.append(table)

    def load_table_from_file(self, f, destination, job_config=None, location=None):
        lines = f.read().decode("utf-8").strip().split("\n")
        rows = len(lines) - 1  # minus the header
        self.loads.append({"destination": destination, "config": job_config, "rows": rows, "header": lines[0]})
        return FakeJob(rows + self.row_error)


def build_db(tmp_path):
    db = make_db(tmp_path)  # raw.delivery_orders with 4 test orders
    backfill_weather.run(db, session=FakeSession(), delay=0)
    pull_forecast.run(db, session=FakeSession(), delay=0, now=datetime(2026, 12, 16, 6, 0))
    pull_forecast.run(db, session=FakeSession(), delay=0, now=datetime(2026, 12, 17, 6, 0))
    return db


def test_publish_uses_load_jobs_and_expected_tables(tmp_path):
    client = FakeClient()
    loaded = pub.publish(build_db(tmp_path), "my-proj", "US", client=client)
    destinations = [load["destination"] for load in client.loads]
    assert destinations == [
        "my-proj.raw.delivery_orders",
        "my-proj.raw.weather_hourly_historical",
        "my-proj.raw.weather_forecast_hourly$20261217",   # only the newest snapshot's partition
    ]
    assert loaded == {"delivery_orders": 4, "weather_hourly_historical": 6, "weather_forecast_hourly": 6}
    assert all(load["config"].write_disposition == "WRITE_TRUNCATE" for load in client.loads)
    assert client.datasets == [("raw", "US")]


def test_forecast_table_is_partitioned_by_load_date_and_schema_is_typed(tmp_path):
    client = FakeClient()
    pub.publish(build_db(tmp_path), "my-proj", "US", client=client)
    table = client.tables[0]
    assert table.time_partitioning.field == "load_date"
    types = {f.name: f.field_type for f in table.schema}
    assert types["load_date"] == "DATE" and types["loaded_at"] == "TIMESTAMP"
    assert types["temperature_2m"] == "FLOAT64" and types["time"] == "STRING"


def test_orders_are_loaded_as_text(tmp_path):
    client = FakeClient()
    pub.publish(build_db(tmp_path), "my-proj", "US", client=client)
    orders_schema = client.loads[0]["config"].schema
    assert {f.field_type for f in orders_schema} == {"STRING"}


def test_row_count_mismatch_fails_loudly(tmp_path):
    with pytest.raises(RuntimeError, match="expected"):
        pub.publish(build_db(tmp_path), "my-proj", "US", client=FakeClient(row_error=1))
