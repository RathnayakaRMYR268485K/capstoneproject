"""Step 3b - long-term EDA (Milestone 3): full 2007-2025 history and the weather-dengue relationship.

Figures
  09_yearly_totals_full.png     national yearly cases 2007-2025 (epidemic years)
  10_seasonal_profile_full.png  mean share of yearly cases by calendar month, full history vs last 48 months
  11_weather_lag_correlation.png  pooled within-district correlation of log cases with rainfall/temperature
                                  at lags 0-6 months (motivates the lagged weather features)
Tables
  outputs/m3/eda_yearly_full.csv, outputs/m3/eda_weather_lag_corr.csv
"""
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config import *

M3 = OUT / "m3"
M3.mkdir(exist_ok=True)
INK, MUTED = "#0b0b0b", "#52514e"
C1, C2, C3 = "#2a78d6", "#eb6834", "#1baf7a"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e4e3df", "grid.linewidth": 0.6, "font.size": 9})


def run():
    d = pd.read_csv(PROC / "monthly_district_full.csv", parse_dates=["month"])
    nat = d.groupby("month")["cases"].sum()

    # 9 yearly totals
    yearly = nat.groupby(nat.index.year).sum()
    yearly.to_csv(M3 / "eda_yearly_full.csv", header=["cases"], index_label="year")
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.bar(yearly.index, yearly.values, color=C1, width=0.7)
    for y in yearly.nlargest(3).index:
        ax.annotate(f"{yearly[y]:,}", (y, yearly[y]), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=7, color=MUTED)
    ax.set(title="National dengue cases per year, 2007-2025 (2025: Jan-Nov)", ylabel="Cases")
    ax.set_xticks(yearly.index); ax.tick_params(axis="x", rotation=45)
    fig.tight_layout(); fig.savefig(FIG / "09_yearly_totals_full.png", dpi=170); plt.close(fig)

    # 10 seasonal profile: share of each year's cases falling in each calendar month
    s = nat.to_frame("c")
    s["y"], s["m"] = s.index.year, s.index.month
    s = s[s.y <= 2024]                                         # complete years only
    s["share"] = s.c / s.groupby("y").c.transform("sum") * 100
    full_prof = s.groupby("m").share.agg(["mean", "std"])
    recent = s[s.y >= 2022].groupby("m").share.mean()
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.fill_between(full_prof.index, full_prof["mean"] - full_prof["std"], full_prof["mean"] + full_prof["std"],
                    color=C1, alpha=0.15, lw=0)
    ax.plot(full_prof.index, full_prof["mean"], "o-", color=C1, label="2007-2024 mean (band = +/-1 sd)")
    ax.plot(recent.index, recent.values, "s--", color=C2, label="2022-2024 mean")
    ax.set(title="Seasonal profile: % of a year's cases by month", xlabel="Month", ylabel="% of yearly cases")
    ax.set_xticks(range(1, 13)); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "10_seasonal_profile_full.png", dpi=170); plt.close(fig)

    # 11 lagged weather correlation (pooled within-district, seasonally adjusted)
    wf = PROC / "weather_monthly_district.csv"
    if not wf.exists():
        print("No weather file - skipping weather correlation"); return
    w = pd.read_csv(wf, parse_dates=["month"])
    m = d.merge(w, on=["district", "month"], how="left").sort_values(["district", "month"])
    m["lc"] = np.log1p(m.cases)
    m["lrain"] = np.log1p(m.rain_mm)
    rows = []
    for var, lab in (("lrain", "rainfall (log)"), ("temp_c", "mean temperature"), ("rh_pct", "relative humidity")):
        for lag in range(0, 7):
            x = m.groupby("district")[var].shift(lag)
            # remove district x calendar-month means from both series, so correlation is not just shared seasonality
            cal = m.month.dt.month
            xa = x - x.groupby([m.district, cal]).transform("mean")
            ya = m.lc - m.lc.groupby([m.district, cal]).transform("mean")
            ok = xa.notna() & ya.notna()
            rows.append(dict(variable=lab, lag=lag, corr=float(np.corrcoef(xa[ok], ya[ok])[0, 1]), n=int(ok.sum())))
    cr = pd.DataFrame(rows)
    cr.to_csv(M3 / "eda_weather_lag_corr.csv", index=False)
    fig, ax = plt.subplots(figsize=(7, 3.4))
    for (lab, g), c in zip(cr.groupby("variable", sort=False), (C1, C2, C3)):
        ax.plot(g.lag, g["corr"], "o-", color=c, label=lab)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set(title="Correlation of log cases with weather k months earlier\n(district x calendar-month means removed)",
           xlabel="Lag k (months)", ylabel="Pearson r")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "11_weather_lag_correlation.png", dpi=170); plt.close(fig)
    print(cr.pivot(index="lag", columns="variable", values="corr").round(3).to_string())
    print(yearly.to_string())


if __name__ == "__main__":
    run()
