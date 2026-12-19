@echo off
REM Full pipeline (Windows). Prereq: data\raw\srilanka_weekly_dengue.csv
REM Weather: data\raw\weather_daily_district.csv is in the repo; fetch_weather.py re-downloads only with --force.
cd /d "%~dp0src"
python preprocess.py || exit /b 1
python fetch_weather.py || exit /b 1
python eda.py || exit /b 1
python eda_longterm.py || exit /b 1
python clustering.py || exit /b 1
REM Milestone 3 experiment, about 45 minutes on 12 CPU threads
python forecast.py || exit /b 1
python forecast_2026.py || exit /b 1
python dashboard_mockup.py || exit /b 1
echo Done. Launch dashboard:  cd .. ^&^& streamlit run app.py
