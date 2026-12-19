"""Step 5b - month-by-month 2026 outlook for the dashboard's "2026 Forecast / Predictions" tab.

Uses the model selected in the Milestone 3 experiment (SARIMA(1,0,1)(0,1,1)12 per district, fitted on all data
to November 2025) to forecast every month from December 2025 to December 2026 (h = 1..13).

* 80% intervals: the empirical log-residual quantiles from the validation + test back-tests (forecast.py) at
  h = 1, 3, 6, 12, linearly interpolated for the other horizons (h = 13 uses the h = 12 values).
* Risk level: predicted incidence per 100,000 compared with every district-month of the 2021-2025
  surveillance window (Dec 2021 - Nov 2025): Low < 50th percentile <= Moderate < 80th percentile <= High.
* Historical comparison: the district's mean cases in the same calendar month over Dec 2021 - Nov 2025
  (four values per calendar month).
Run after forecast.py:  python src/forecast_2026.py   -> outputs/forecast_2026.csv, outputs/forecast_2026_meta.json
"""
import json

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from config import *
from forecast import M3, HORIZONS, load, sarima_path, interval_factors

STEPS = 13                  # Dec 2025 (h = 1) ... Dec 2026 (h = 13)
RISK_PCT = (50, 80)         # percentiles of 2021-2025 district-month incidence


def interpolated_factors(f, steps):
    out = {}
    for lv in ("district", "national"):
        lo = [f[(h, lv)][0] for h in HORIZONS]
        hi = [f[(h, lv)][1] for h in HORIZONS]
        for h in range(1, steps + 1):
            out[(h, lv)] = (float(np.interp(h, HORIZONS, lo)), float(np.interp(h, HORIZONS, hi)))
    return out


def risk_level(inc, cut):
    return "Low" if inc < cut[0] else "Moderate" if inc < cut[1] else "High"


def main():
    Y, _ = load()
    L = np.log1p(Y.values)
    last = Y.index[-1]
    summ = json.loads((M3 / "run_summary.json").read_text())
    model = summ["selected_model"]
    if model != "sarima":
        raise SystemExit(f"forecast_2026.py expects SARIMA as the selected model, got {model}")

    bt = pd.concat([pd.read_csv(M3 / f"backtest_{s}.csv") for s in ("validation", "test")])
    fac = interpolated_factors(interval_factors(bt, model), STEPS)

    paths = Parallel(n_jobs=-1)(delayed(sarima_path)(L[:, j], STEPS) for j in range(L.shape[1]))
    P = np.column_stack(paths)                                    # STEPS x districts

    win = pd.read_csv(PROC / "monthly_district.csv", parse_dates=["month"])    # 2021-12 .. 2025-11
    cut = tuple(float(np.percentile(win.incidence_per_100k, q)) for q in RISK_PCT)
    win["cal"] = win.month.dt.month
    hist = win.groupby(["district", "cal"]).cases.mean()
    hist_nat = win.groupby(["month", "cal"]).cases.sum().groupby("cal").mean()
    pop = {d: v[3] for d, v in DISTRICTS.items()}

    rows = []
    for h in range(1, STEPS + 1):
        target = last + pd.DateOffset(months=h)
        for j, dist in enumerate(list(Y.columns) + ["NATIONAL"]):
            nat = dist == "NATIONAL"
            v = float(P[h - 1].sum() if nat else P[h - 1, j])
            lo, hi = fac[(h, "national" if nat else "district")]
            p = sum(pop.values()) if nat else pop[dist]
            inc = v / p * 1e5
            ha = float(hist_nat.loc[target.month] if nat else hist.loc[(dist, target.month)])
            rows.append(dict(district=dist, target_month=target, horizon=h, model=model, forecast=v,
                             lower80=max(0.0, float(np.expm1(np.log1p(v) + lo))),
                             upper80=float(np.expm1(np.log1p(v) + hi)),
                             incidence_per_100k=inc, risk_level=risk_level(inc, cut),
                             hist_avg_same_month=ha,
                             change_vs_hist_pct=(v - ha) / ha * 100 if ha > 0 else np.nan))
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "forecast_2026.csv", index=False)
    meta = dict(model=model, fitted_through=str(last.date()), steps=STEPS,
                risk_thresholds_incidence_per_100k={"moderate_from": round(cut[0], 2), "high_from": round(cut[1], 2)},
                risk_percentiles=RISK_PCT, history_window="2021-12 to 2025-11",
                interval_note="80% empirical intervals from validation+test residuals, interpolated between h=1,3,6,12")
    (OUT / "forecast_2026_meta.json").write_text(json.dumps(meta, indent=2))
    y26 = out[out.target_month.dt.year == 2026]
    nat = y26[y26.district == "NATIONAL"]
    print(f"risk cut-offs per 100k/month: moderate >= {cut[0]:.2f}, high >= {cut[1]:.2f}")
    print(f"national 2026 total: {nat.forecast.sum():,.0f} (2021-25 calendar-year average of monthly means: "
          f"{nat.hist_avg_same_month.sum():,.0f})")
    print(nat[["target_month", "forecast", "lower80", "upper80", "hist_avg_same_month"]].round({"forecast": 0, "lower80": 0, "upper80": 0, "hist_avg_same_month": 0}).to_string(index=False))
    print(y26[y26.district != "NATIONAL"].groupby("risk_level").size())


if __name__ == "__main__":
    main()
