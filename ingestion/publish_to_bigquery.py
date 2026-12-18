"""Script 4: publish the raw tables from the local DuckDB file to BigQuery.

Why this script exists: the BigQuery sandbox (no credit card) does not support DML
(INSERT / UPDATE / DELETE / MERGE) or streaming, so everything here uses LOAD JOBS, which are supported.
Why a daily full reload: sandbox tables expire after 60 days, so the static tables are rebuilt each run.

  raw.delivery_orders            full reload (WRITE_TRUNCATE)
  raw.weather_hourly_historical  full reload (WRITE_TRUNCATE)
  raw.weather_forecast_hourly    today's snapshot replaces today's partition only (WRITE_TRUNCATE on the
                                 partition), so a same-day re-run never duplicates and older snapshots stay

Needs env vars GCP_PROJECT_ID, GOOGLE_APPLICATION_CREDENTIALS and optionally BQ_LOCATION (default US).
Usage (from the repo root):
    python ingestion/publish_to_bigquery.py
"""
import argparse
import logging
import os
import sys
import tempfile
from pathlib import Path

import duckdb
from google.cloud import bigquery

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

log = logging.getLogger("publish_to_bigquery")
DATASET = "raw"
DUCKDB_TO_BQ = {
    "VARCHAR": "STRING", "DOUBLE": "FLOAT64", "INTEGER": "INT64", "BIGINT": "INT64",
    "TIMESTAMP": "TIMESTAMP", "DATE": "DATE", "BOOLEAN": "BOOL",
}


def bq_schema(con, table: str) -> list:
    """BigQuery schema built from the DuckDB column types of raw.<table>."""
    rows = con.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = 'raw' AND table_name = ? ORDER BY ordinal_position", [table],
    ).fetchall()
    fields = []
    for name, dtype in rows:
        if dtype not in DUCKDB_TO_BQ:
            raise ValueError(f"No BigQuery type mapped for DuckDB type {dtype} (column {name})")
        fields.append(bigquery.SchemaField(name, DUCKDB_TO_BQ[dtype]))
    return fields


def export_csv(con, select_sql: str, path: Path) -> int:
    """Write a query result to a CSV file with a header and return its row count."""
    con.execute(f"COPY ({select_sql}) TO '{path.as_posix()}' (FORMAT CSV, HEADER)")
    return con.execute(f"SELECT COUNT(*) FROM ({select_sql})").fetchall()[0][0]


def load_csv(client, path: Path, destination: str, schema: list, location: str, expected_rows: int) -> None:
    """Load a CSV into BigQuery, replacing the destination, and fail if the row count is not as expected."""
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1,
        schema=schema,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        allow_quoted_newlines=True,
    )
    with open(path, "rb") as f:
        job = client.load_table_from_file(f, destination, job_config=job_config, location=location)
    job.result()
    if job.output_rows != expected_rows:
        raise RuntimeError(f"{destination}: loaded {job.output_rows} rows, expected {expected_rows}")
    log.info("%s: %s rows loaded", destination, job.output_rows)


def publish(db_path: Path, project: str, location: str = "US", client=None) -> dict:
    """Publish all three raw tables. Returns {table: rows}."""
    client = client or bigquery.Client(project=project)
    dataset = bigquery.Dataset(f"{project}.{DATASET}")
    dataset.location = location
    client.create_dataset(dataset, exists_ok=True)

    con = duckdb.connect(str(db_path), read_only=True)
    loaded = {}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for table in ("delivery_orders", "weather_hourly_historical"):
                path = tmp / f"{table}.csv"
                rows = export_csv(con, f"SELECT * FROM raw.{table}", path)
                load_csv(client, path, f"{project}.{DATASET}.{table}", bq_schema(con, table), location, rows)
                loaded[table] = rows

            # Forecast: partitioned by load_date; only the newest snapshot replaces its own partition
            latest = con.execute("SELECT MAX(load_date) FROM raw.weather_forecast_hourly").fetchall()[0][0]
            schema = bq_schema(con, "weather_forecast_hourly")
            table = bigquery.Table(f"{project}.{DATASET}.weather_forecast_hourly", schema=schema)
            table.time_partitioning = bigquery.TimePartitioning(
                type_=bigquery.TimePartitioningType.DAY, field="load_date")
            client.create_table(table, exists_ok=True)
            path = tmp / "weather_forecast_hourly.csv"
            rows = export_csv(
                con, f"SELECT * FROM raw.weather_forecast_hourly WHERE load_date = DATE '{latest}'", path)
            partition = latest.strftime("%Y%m%d")
            load_csv(client, path, f"{project}.{DATASET}.weather_forecast_hourly${partition}",
                     schema, location, rows)
            loaded["weather_forecast_hourly"] = rows
    finally:
        con.close()
    return loaded


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Publish raw tables from DuckDB to BigQuery.")
    parser.add_argument("--db", type=Path, default=common.DEFAULT_DB)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    project = os.environ.get("GCP_PROJECT_ID")
    if not project:
        log.error("GCP_PROJECT_ID is not set")
        return 1
    loaded = publish(args.db, project, os.environ.get("BQ_LOCATION", "US"))
    log.info("DONE: %s", loaded)
    return 0


if __name__ == "__main__":
    sys.exit(main())
