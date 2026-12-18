"""Shared settings and helpers for the weather ingestion scripts."""
from pathlib import Path

import duckdb
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "dev.duckdb"

# Weather is keyed to a 0.5-degree grid cell (about 55 km) to limit API calls.
CELL_SIZE = 0.5
# Rough India bounding box, used only to skip clearly invalid coordinates (assumption A-02).
LAT_RANGE = (6, 38)
LON_RANGE = (68, 98)
TIMEZONE = "Asia/Kolkata"   # assumption A-04: orders are in local time

HOURLY_VARIABLES = [
    "temperature_2m", "precipitation", "rain", "weather_code",
    "visibility", "cloud_cover", "wind_speed_10m", "wind_gusts_10m",
]
# Source chosen after the Phase 2 probe: the archive endpoint returned no visibility for our
# cell, while the historical-forecast endpoint returned every variable for the full date range.
HISTORICAL_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_SECONDS = 30

VARIABLE_COLUMNS_SQL = ", ".join(f"{v} DOUBLE" for v in HOURLY_VARIABLES)


def make_session() -> requests.Session:
    """HTTP session that retries rate-limit (429) and server errors with growing waits."""
    retry = Retry(
        total=5, backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"], respect_retry_after_header=True,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def get_cells(con: duckdb.DuckDBPyConnection) -> list[tuple[float, float]]:
    """Distinct grid-cell centres of store locations, skipping invalid coordinates."""
    sql = f"""
        WITH o AS (
            SELECT TRY_CAST(Store_Latitude AS DOUBLE) AS slat, TRY_CAST(Store_Longitude AS DOUBLE) AS slon,
                   TRY_CAST(Drop_Latitude AS DOUBLE)  AS dlat, TRY_CAST(Drop_Longitude AS DOUBLE)  AS dlon
            FROM raw.delivery_orders
        )
        SELECT DISTINCT ROUND(slat / {CELL_SIZE}) * {CELL_SIZE} AS cell_lat,
                        ROUND(slon / {CELL_SIZE}) * {CELL_SIZE} AS cell_lon
        FROM o
        WHERE slat BETWEEN {LAT_RANGE[0]} AND {LAT_RANGE[1]} AND slon BETWEEN {LON_RANGE[0]} AND {LON_RANGE[1]}
          AND dlat BETWEEN {LAT_RANGE[0]} AND {LAT_RANGE[1]} AND dlon BETWEEN {LON_RANGE[0]} AND {LON_RANGE[1]}
        ORDER BY 1, 2
    """
    return [(float(a), float(b)) for a, b in con.execute(sql).fetchall()]


def get_order_date_range(con: duckdb.DuckDBPyConnection) -> tuple[str, str]:
    """First and last order date (YYYY-MM-DD) in the raw orders."""
    lo, hi = con.execute(
        "SELECT MIN(TRY_CAST(Order_Date AS DATE)), MAX(TRY_CAST(Order_Date AS DATE)) FROM raw.delivery_orders"
    ).fetchall()[0]  # fetchall closes the result so the connection can be reused
    return str(lo), str(hi)


def fetch_json(session, url: str, params: dict) -> dict:
    """GET one API call; raises an error on a non-200 response."""
    resp = session.get(url, params=params, timeout=TIMEOUT_SECONDS)
    resp.raise_for_status()
    return resp.json()


def hourly_frame(cell_lat: float, cell_lon: float, payload: dict) -> pd.DataFrame:
    """Flatten an Open-Meteo hourly response into one row per hour."""
    hourly = payload["hourly"]
    n = len(hourly["time"])
    df = pd.DataFrame({
        "cell_lat": [cell_lat] * n,
        "cell_lon": [cell_lon] * n,
        "grid_lat": [payload.get("latitude")] * n,   # grid cell the API actually used
        "grid_lon": [payload.get("longitude")] * n,
        "time": hourly["time"],
    })
    for var in HOURLY_VARIABLES:
        df[var] = pd.array(hourly.get(var, [None] * n), dtype="Float64")
    return df


def upsert(con: duckdb.DuckDBPyConnection, table: str, df: pd.DataFrame) -> None:
    """Insert rows, replacing any row with the same primary key (this makes re-runs safe)."""
    con.register("batch", df)
    try:
        con.execute(f"INSERT OR REPLACE INTO {table} BY NAME SELECT * FROM batch")
    finally:
        con.unregister("batch")
