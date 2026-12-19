#!/bin/sh
# Full pipeline. Prereq: data/raw/srilanka_weekly_dengue.csv (see scripts/01_export_dengue_csv.R)
# Weather: data/raw/weather_daily_district.csv is in the repo; fetch_weather.py re-downloads only with --force.
set -e
cd "$(dirname "$0")/src"
python3 preprocess.py
python3 fetch_weather.py
python3 eda.py
python3 eda_longterm.py
python3 clustering.py
python3 forecast.py          # Milestone 3 experiment, ~45 min on 12 CPU threads
python3 forecast_2026.py     # month-by-month 2026 outlook for the dashboard
python3 dashboard_mockup.py
echo "Done. Launch dashboard:  cd .. && streamlit run app.py"
