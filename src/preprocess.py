"""Step 2 - preprocessing: clean, standardise, validate, aggregate weekly -> monthly.

Outputs
  data/processed/monthly_district_full.csv  all complete months (2007-01 .. latest)  -> forecasting
  data/processed/monthly_district.csv       latest 48 complete months               -> EDA, clustering, dashboard
  data/processed/weekly_district_window.csv weekly rows inside the 48-month window
  outputs/data_quality_report.json

Milestone 3 change: weeks are assigned to months by each row's own mid-week date (start + 3 days)
instead of a fixed 7-day grid, because the source has two irregular weeks in 2009 (6 and 8 days)
that shifted the grid and created spurious "missing" weeks over the full history.
"""
import json
import sys

import numpy as np
import pandas as pd

from config import *


def load_raw(path=None):
    path = Path(path) if path else RAW / "srilanka_weekly_dengue.csv"
    if not path.exists():
        sys.exit(f"Missing {path}. Run scripts/01_export_dengue_csv.R first (see README).")
    return pd.read_csv(path)


def preprocess(df: pd.DataFrame):
    q = {"raw_rows": len(df)}
    df = df.copy()
    df.columns = [c.strip().lower().replace(".", "_") for c in df.columns]
    df["district"] = df["district"].map(lambda s: KEY2NAME.get(norm_key(s)))
    q["unmapped_district_rows"] = int(df["district"].isna().sum())
    df = df.dropna(subset=["district"])
    q["true_duplicate_rows"] = int(df.duplicated(["district", "start_date"]).sum())
    if MERGE_KALMUNAI_INTO_AMPARA:
        q["kalmunai_rows_merged_into_ampara"] = int((df["district"] == "Kalmunai").sum())
        df["district"] = df["district"].replace({"Kalmunai": "Ampara"})
    df["start_date"] = pd.to_datetime(df["start_date"], errors="coerce")
    q["bad_date_rows"] = int(df["start_date"].isna().sum())
    df = df.dropna(subset=["start_date"])
    df["cases"] = pd.to_numeric(df["cases"], errors="coerce")
    q["missing_cases"] = int(df["cases"].isna().sum())
    q["negative_cases"] = int((df["cases"] < 0).sum())
    df.loc[df["cases"] < 0, "cases"] = np.nan
    key = ["district", "start_date"]
    q["district_weeks_summed_after_merge"] = int(df.duplicated(key).sum())
    wk = df.groupby(key, as_index=False).agg(cases=("cases", "sum"))

    # week -> month by the week's own mid-date
    wk["month"] = (wk["start_date"] + pd.Timedelta(days=3)).dt.to_period("M").dt.to_timestamp()
    mo = (wk.groupby(["district", "month"])
          .agg(cases=("cases", "sum"), n_weeks=("cases", "count")).reset_index())
    # a month is complete when every district reports at least 4 weeks in it
    ok = mo.groupby("month")["n_weeks"].min()
    complete = ok[ok >= 4].index
    q["incomplete_months_dropped"] = [str(m.date()) for m in ok.index.difference(complete)]
    mo = mo[mo.month.isin(complete)]
    first, last = mo.month.min(), mo.month.max()
    full = pd.MultiIndex.from_product([sorted(mo.district.unique()), pd.date_range(first, last, freq="MS")],
                                      names=["district", "month"])
    mo = mo.set_index(["district", "month"]).reindex(full).reset_index()
    mo["imputed"] = mo["cases"].isna()
    q["imputed_district_months_full"] = int(mo["imputed"].sum())
    mo["cases"] = mo.groupby("district")["cases"].transform(lambda s: s.interpolate(limit_direction="both"))
    mo["cases"] = mo["cases"].round().clip(lower=0).astype(int)
    mo["province"] = mo["district"].map(lambda d: DISTRICTS[d][0])
    mo["population"] = mo["district"].map(lambda d: DISTRICTS[d][3])
    mo["incidence_per_100k"] = mo["cases"] / mo["population"] * 1e5
    mo = mo.drop(columns="n_weeks")

    w_first = last - pd.DateOffset(months=N_MONTHS - 1)
    win = mo[mo.month >= w_first].copy()
    q.update(full_start=str(first.date()), full_end=str(last.date()), full_n_months=int(mo.month.nunique()),
             full_total_cases=int(mo.cases.sum()),
             window_start=str(w_first.date()), window_end=str(last.date()), n_months=int(win.month.nunique()),
             n_districts=int(win.district.nunique()), total_cases_in_window=int(win.cases.sum()),
             imputed_district_months=int(win["imputed"].sum()))
    wk_out = wk[wk.month.between(w_first, last)][["district", "start_date", "cases"]]
    return mo, win, wk_out, q


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else None
    full, win, wk, q = preprocess(load_raw(src))
    full.to_csv(PROC / "monthly_district_full.csv", index=False)
    win.to_csv(PROC / "monthly_district.csv", index=False)
    wk.to_csv(PROC / "weekly_district_window.csv", index=False)
    (OUT / "data_quality_report.json").write_text(json.dumps(q, indent=2))
    print(json.dumps(q, indent=2))
