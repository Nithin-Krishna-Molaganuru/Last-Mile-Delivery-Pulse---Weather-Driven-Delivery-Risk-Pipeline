"""One-off probe: which Open-Meteo variables exist for our dates and region?

Calls two historical sources for ONE location and the full order date range,
then prints, per variable, how many hourly values came back non-null.
Writes nothing to the database. Run it on your own machine (needs internet).

Usage (from the repo root):
    python ingestion/probe_open_meteo.py
"""
import requests

LAT, LON = 26.8959, 75.7947          # most common store location cell in the orders data
START, END = "2022-02-11", "2022-04-06"
EXPECTED_HOURS = 55 * 24              # 55 calendar days
VARIABLES = [
    "temperature_2m", "precipitation", "rain", "weather_code",
    "visibility", "cloud_cover", "wind_speed_10m", "wind_gusts_10m",
]
SOURCES = {
    "archive (reanalysis)": "https://archive-api.open-meteo.com/v1/archive",
    "historical-forecast": "https://historical-forecast-api.open-meteo.com/v1/forecast",
}


def probe(name: str, url: str) -> None:
    params = {
        "latitude": LAT, "longitude": LON,
        "start_date": START, "end_date": END,
        "hourly": ",".join(VARIABLES),
        "timezone": "Asia/Kolkata",
    }
    print(f"\n=== {name} ===")
    try:
        resp = requests.get(url, params=params, timeout=30)
    except requests.RequestException as exc:
        print("request failed:", exc)
        return
    print("HTTP status:", resp.status_code)
    body = resp.json()
    if resp.status_code != 200:
        print("error body:", body)
        return
    hourly = body["hourly"]
    times = hourly["time"]
    print("grid cell used:", body.get("latitude"), body.get("longitude"),
          "| hours returned:", len(times), "of expected", EXPECTED_HOURS)
    print("first/last time:", times[0], times[-1])
    for var in VARIABLES:
        values = hourly.get(var)
        if values is None:
            print(f"  {var:16s} not returned")
        else:
            print(f"  {var:16s} non-null {sum(v is not None for v in values)} / {len(values)}")


if __name__ == "__main__":
    for source_name, source_url in SOURCES.items():
        probe(source_name, source_url)
