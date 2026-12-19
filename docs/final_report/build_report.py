"""Builds the Milestone 3 final report (Word) from the pipeline outputs.

  python docs/final_report/make_figures.py
  python docs/final_report/build_report.py      -> Final_Report_Dengue_Forecasting_Sri_Lanka.docx
Every number in the report is read from outputs/ at build time, so the report always matches the code.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from docx_helpers import Report  # noqa: E402
from report_text import write_all  # noqa: E402

OUT, M3 = ROOT / "outputs", ROOT / "outputs" / "m3"

ctx = dict(
    root=ROOT, here=HERE, figs=HERE / "figures", ofigs=OUT / "figures",
    dq=json.load(open(OUT / "data_quality_report.json")),
    summ=json.load(open(M3 / "run_summary.json")),
    met=pd.read_csv(M3 / "metrics.csv"),
    dm=pd.read_csv(M3 / "dm_tests.csv"),
    cov=pd.read_csv(M3 / "interval_coverage_test.csv"),
    tune=pd.read_csv(M3 / "gbm_tuning_validation.csv"),
    dskill=pd.read_csv(M3 / "district_skill_test.csv"),
    regime=pd.read_csv(M3 / "regime_errors_test.csv"),
    imp=pd.read_csv(M3 / "feature_importance.csv"),
    fc=pd.read_csv(OUT / "forecasts.csv", parse_dates=["target_month"]),
    f26=pd.read_csv(OUT / "forecast_2026.csv", parse_dates=["target_month"]),
    f26meta=json.load(open(OUT / "forecast_2026_meta.json")),
    yearly=pd.read_csv(M3 / "eda_yearly_full.csv"),
    wcorr=pd.read_csv(M3 / "eda_weather_lag_corr.csv"),
    clusters=pd.read_csv(OUT / "district_clusters.csv"),
    kval=pd.read_csv(OUT / "kmeans_validation.csv"),
    edasum=pd.read_csv(OUT / "eda_district_summary.csv"),
    prov=pd.read_csv(OUT / "eda_province_share.csv"),
    bt_test=pd.read_csv(M3 / "backtest_test.csv", parse_dates=["origin", "target"]),
)

r = Report()
write_all(r, ctx)
out = HERE / "Final_Report_Dengue_Forecasting_Sri_Lanka.docx"
r.save(out)
print("wrote", out)
