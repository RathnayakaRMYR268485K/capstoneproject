"""Step 1b - weather data collection (Milestone 3).

Downloads daily rainfall, mean temperature and mean relative humidity for each district centre
from the Open-Meteo Historical Weather API (ERA5 reanalysis, https://open-meteo.com/en/docs/historical-weather-api,
free, no API key, CC BY 4.0), then aggregates to calendar months.

Outputs
  data/raw/weather_daily_district.csv        district, date, precip_mm, temp_mean_c, rh_mean_pct
  data/processed/weather_monthly_district.csv district, month, rain_mm, temp_c, rh_pct, rain_days

Run once (needs internet):  python fetch_weather.py
The pipeline still runs without these files; weather features are then skipped.
"""
import io
import sys
import time

import pandas as pd
import requests

from config import DISTRICTS, PROC, RAW

URL = "https://archive-api.open-meteo.com/v1/archive"
START, END = "2006-12-01", "2025-11-30"
DAILY = "precipitation_sum,temperature_2m_mean,relative_humidity_2m_mean"
RAW_FILE = RAW / "weather_daily_district.csv"
MONTHLY_FILE = PROC / "weather_monthly_district.csv"


CACHE = RAW / "weather_cache"


def fetch_district(name, lat, lon, retries=8):
    """One district's daily series; cached per district so an interrupted run resumes."""
    cache = CACHE / f"{name.replace(' ', '_')}.csv"
    if cache.exists():
        return pd.read_csv(cache)
    params = dict(latitude=lat, longitude=lon, start_date=START, end_date=END,
                  daily=DAILY, timezone="Asia/Colombo", format="csv")
    for attempt in range(retries):
        r = requests.get(URL, params=params, timeout=120,
                         headers={"User-Agent": "dengue-capstone-pipeline/1.0"})
        if r.status_code == 200:
            # CSV response: 2 metadata lines, a blank line, then the daily table
            txt = r.text.split("\n\n", 1)[-1]
            df = pd.read_csv(io.StringIO(txt))
            df.columns = ["date", "precip_mm", "temp_mean_c", "rh_mean_pct"]
            df.insert(0, "district", name)
            CACHE.mkdir(parents=True, exist_ok=True)
            df.to_csv(cache, index=False)
            return df
        # 429 = free-tier rate limit (a 19-year request counts as several calls): wait it out
        wait = 65 if r.status_code == 429 else 5 * (attempt + 1)
        print(f"  {name}: HTTP {r.status_code}, retrying in {wait}s")
        time.sleep(wait)
    raise RuntimeError(f"{name}: HTTP {r.status_code} {r.text[:200]}")


def to_monthly(daily: pd.DataFrame) -> pd.DataFrame:
    daily = daily.copy()
    daily["month"] = pd.to_datetime(daily["date"]).dt.to_period("M").dt.to_timestamp()
    return (daily.groupby(["district", "month"])
            .agg(rain_mm=("precip_mm", "sum"), temp_c=("temp_mean_c", "mean"),
                 rh_pct=("rh_mean_pct", "mean"), rain_days=("precip_mm", lambda s: int((s >= 1).sum())))
            .reset_index())


def main():
    if RAW_FILE.exists() and "--force" not in sys.argv:
        daily = pd.read_csv(RAW_FILE)
        print(f"Using cached {RAW_FILE} ({len(daily):,} rows); pass --force to re-download")
    else:
        parts = []
        for name, (_, lat, lon, _) in DISTRICTS.items():
            parts.append(fetch_district(name, lat, lon))
            print(f"  {name:<13} {len(parts[-1]):,} days")
            time.sleep(1.0)                     # be polite to the free API
        daily = pd.concat(parts, ignore_index=True)
        daily.to_csv(RAW_FILE, index=False)
    m = to_monthly(daily)
    m.to_csv(MONTHLY_FILE, index=False)
    print(f"Monthly weather: {m.district.nunique()} districts, {m.month.min():%Y-%m} to {m.month.max():%Y-%m}, "
          f"missing values: {int(m.isna().sum().sum())}")


if __name__ == "__main__":
    main()
