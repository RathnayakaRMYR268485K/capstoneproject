# Reproducibility checklist (Milestone 3)

Checklist from the CS5998 student guide (Appendix A). The same table is Appendix A of the
[final report](final_report/Final_Report_Dengue_Forecasting_Sri_Lanka.pdf).

## 1. Code and environment

| Item | Done | Where / detail |
|---|---|---|
| Dependencies listed | Yes | `requirements.txt` pins every package version. Python 3.14.6. R + `denguedatahub` only for the optional raw-data export (`scripts/01_export_dengue_csv.R`). |
| Hardware specified | Yes | Laptop: Intel Core 5 210H (8 cores / 12 threads), 31.6 GB RAM, Windows 11, no GPU. Full forecasting experiment about 31 min; `python src/forecast.py --analyse` under 1 min. |
| Random seeds | Yes | `RANDOM_STATE = 42` in `src/config.py`: Random Forest, gradient boosting, K-means, permutation importance and polling-division points. SARIMA is deterministic. |

## 2. Data

| Item | Done | Where / detail |
|---|---|---|
| Data availability | Yes | All sources are public: Epidemiology Unit weekly reports (via `denguedatahub`), Open-Meteo/ERA5 weather, geoBoundaries ADM2, 2012 Census. Raw tables are committed in `data/raw/`; `src/fetch_weather.py --force` re-downloads the weather. |
| Splits defined | Yes | By target month (`src/config.py`): training from 2007-01, expanding and refit at every origin; validation 2019-12 to 2022-11 (tuning, selection, interval calibration); test 2022-12 to 2025-11 (reported once). |
| Preprocessing | Yes | `src/preprocess.py`; report Section 4. Every check is logged in `outputs/data_quality_report.json`. |

## 3. Model and training

| Item | Done | Where / detail |
|---|---|---|
| Hyperparameters | Yes | Report Appendix B and `outputs/m3/run_summary.json`. GBM: learning rate 0.03, 15 leaves, 300 iterations, min_samples_leaf 20, L2 1.0 (grid in `outputs/m3/gbm_tuning_validation.csv`). RF: 200 trees, min_samples_leaf 2, max_features 0.6. SARIMA(1,0,1)(0,1,1)12. Batch size / epochs: not applicable (no neural networks). |
| Architecture | Yes | Report Sections 6.2-6.4 (models and features) and Section 7 (system). |

## How to reproduce

```
pip install -r requirements.txt
run_all.bat                      # or: sh run_all.sh   (~35 min)
python docs/final_report/make_figures.py
python docs/final_report/build_report.py
streamlit run app.py
```
