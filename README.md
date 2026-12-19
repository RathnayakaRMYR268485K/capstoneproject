# Forecasting Monthly Dengue Cases Dashboard in Sri Lanka's Districts
Capstone CS5998 (268485K, R. M. Y. R. Rathnayaka) - **Milestone 3: Final Submission**

* Final report: `docs/final_report/Final_Report_Dengue_Forecasting_Sri_Lanka.pdf` (Word source alongside)
* Reproducibility checklist: `docs/Reproducibility_Checklist.md` (also Appendix A of the report)
* Demonstration video (Milestone 3): https://youtu.be/6q6WhrmIYFo (file: `docs/demo/Milestone3_Demo.mp4`), script in `docs/demo/demo_script.md`; Milestone 2 demo: https://youtu.be/VRI8qsCrZmM
  (record your own narration scene by scene with `python docs/demo/record_voice.py`, which then rebuilds the video)
* Milestone 2 report and demo video: `docs/Milestone2_*`, `docs/video/`

## Quick start
```bash
pip install -r requirements.txt          # Python 3.14; exact versions pinned
# 1. Dengue cases (needs internet + R) - ~20 years of weekly district-level cases
Rscript scripts/01_export_dengue_csv.R    # -> data/raw/srilanka_weekly_dengue.csv (already in the repo)
# 2. Full pipeline: preprocess -> weather -> EDA -> K-means -> forecasting experiment (~45 min)
sh run_all.sh                             # Windows: run_all.bat
# 3. Dashboard
streamlit run app.py
```
Both raw inputs are committed (`data/raw/`), so step 1 and the weather download are optional:
`src/fetch_weather.py` reuses `data/raw/weather_daily_district.csv` unless run with `--force`.

## What Milestone 3 adds
* **Full history:** forecasting now trains on Jan 2007 - Nov 2025 (227 months) instead of the last 48 months.
  The 48-month window is kept for the surveillance views (EDA, clustering, dashboard map).
* **More candidate models:** per-district SARIMA and histogram gradient boosting alongside the
  seasonal-naive baseline and the Milestone 2 Random Forest.
* **Weather predictors:** lagged monthly rainfall, temperature and humidity per district (Open-Meteo / ERA5),
  tested as an ablation (with vs without).
* **Proper evaluation protocol:** chronological validation split (targets Dec 2019 - Nov 2022) for tuning,
  model selection and interval calibration; untouched test split (Dec 2022 - Nov 2025) reported once;
  Diebold-Mariano significance tests; per-district and outbreak-period error analysis; permutation importance.

## Layout
| Path | Purpose |
|---|---|
| `scripts/01_export_dengue_csv.R` | Dengue data collection (Epidemiology Unit WER data via `denguedatahub`) |
| `src/config.py` | Paths, districts, seeds, horizons, split dates |
| `src/preprocess.py` | Cleaning, name standardisation, weekly->monthly, full-history + 48-month outputs, quality report |
| `src/fetch_weather.py` | Open-Meteo daily weather per district -> monthly rainfall / temperature / humidity |
| `src/eda.py`, `src/eda_longterm.py` | EDA of the 48-month window and of the full 2007-2025 history (incl. weather lag correlation) |
| `src/clustering.py` | K-means district risk tiers (elbow + silhouette) |
| `src/forecast.py` | Milestone 3 forecasting experiment (all models, tuning, back-tests, tests, intervals, final forecasts) |
| `src/forecast_2026.py` | January-December 2026 monthly outlook with 80% intervals, Low/Moderate/High risk levels and 2021-25 same-month averages (`outputs/forecast_2026.csv`) |
| `src/geo.py`, `src/dashboard_mockup.py` | District boundaries, indicative polling-division points, static mock-up |
| `app.py` | Streamlit dashboard: risk map, trends, clusters, forecasts, model evaluation, 2026 forecast / predictions |
| `outputs/m3/` | Milestone 3 results (metrics, back-test predictions, DM tests, coverage, importance, run summary) |
| `docs/final_report/` | Final report (.docx + .pdf) and the scripts that build its figures and document |

## Known limitations (discussed in the report)
* Case data is published by **district (25)**, not by the 160 electoral divisions in the original proposal.
* Population = 2012 Census, used for incidence only; not refreshed for later years.
* Weather is taken at one point per district (approximate centroid), not area-averaged.
* Reported counts are suspected cases notified to the Epidemiology Unit; under-reporting varies by year.
