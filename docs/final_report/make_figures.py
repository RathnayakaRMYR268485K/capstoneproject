"""Figures for the final report, built only from files in outputs/ (run src/forecast.py first).

Writes docs/final_report/figures/*.png
"""
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
OUT, M3 = ROOT / "outputs", ROOT / "outputs" / "m3"
FIG = Path(__file__).resolve().parent / "figures"
FIG.mkdir(exist_ok=True)

INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
# fixed categorical order (validated palette); colour follows the model, never its rank
COL = {"seasonal_naive": "#52514e", "sarima": "#eb6834", "rf_48m": "#e87ba4", "rf_full": "#2a78d6",
       "gbm_full": "#1baf7a", "rf_weather": "#6250d6", "gbm_weather": "#eda100"}
NAME = {"seasonal_naive": "Seasonal naive (baseline)", "sarima": "SARIMA", "rf_48m": "RF, 48-month window (M2)",
        "rf_full": "RF, full history", "gbm_full": "GBM, full history", "rf_weather": "RF + weather",
        "gbm_weather": "GBM + weather"}
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "font.size": 9, "axes.edgecolor": MUTED,
                     "axes.titlesize": 10, "legend.frameon": False, "lines.linewidth": 1.8})

met = pd.read_csv(M3 / "metrics.csv")
summ = json.load(open(M3 / "run_summary.json"))
SEL = summ["selected_model"]
MODELS = summ["models"]


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=200)
    plt.close(fig)


# 1. skill vs horizon, test split, district and national
fig, axs = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
for ax, lv in zip(axs, ("district", "national")):
    s = met[(met.split == "test") & (met.level == lv)]
    for m in MODELS:
        g = s[s.model == m].sort_values("horizon")
        ax.plot(g.horizon, g.skill_vs_naive_pct, "o-", color=COL[m], label=NAME[m],
                lw=2.6 if m == SEL else 1.4, ms=5 if m == SEL else 3.5, zorder=3 if m == SEL else 2)
    ax.axhline(0, color=INK, lw=0.9)
    ax.set(title=f"{lv.capitalize()} level (test, Dec 2022 - Nov 2025)", xlabel="Forecast horizon (months)",
           xticks=[1, 3, 6, 12])
axs[0].set_ylabel("MAE reduction vs seasonal naive (%)")
h_, l_ = axs[0].get_legend_handles_labels()
fig.legend(h_, l_, loc="lower center", ncol=4, fontsize=8, bbox_to_anchor=(0.5, -0.01))
fig.tight_layout(rect=(0, 0.1, 1, 1))
fig.savefig(FIG / "skill_vs_horizon_test.png", dpi=200); plt.close(fig)

# 2. national back-test (test split) for h=1 and h=6
bt = pd.read_csv(M3 / "backtest_test.csv", parse_dates=["origin", "target"])
fig, axs = plt.subplots(1, 2, figsize=(10, 3.5), sharey=True)
for ax, h in zip(axs, (1, 6)):
    g = bt[(bt.district == "NATIONAL") & (bt.horizon == h)].sort_values("target")
    ax.plot(g.target, g.actual, "-o", color=INK, ms=3, lw=1.6, label="Actual")
    for m in dict.fromkeys(["seasonal_naive", "sarima", "gbm_full", SEL]):
        ax.plot(g.target, g[m], "--" if m == "seasonal_naive" else "-", color=COL[m], label=NAME[m],
                lw=2.2 if m == SEL else 1.4)
    ax.set(title=f"National cases, {h}-month-ahead forecasts (test)")
    ax.tick_params(axis="x", rotation=30, labelsize=7.5)
axs[0].set_ylabel("Cases per month")
h_, l_ = axs[0].get_legend_handles_labels()
fig.legend(h_, l_, loc="lower center", ncol=4, fontsize=8, bbox_to_anchor=(0.5, -0.01))
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(FIG / "backtest_national_test.png", dpi=200); plt.close(fig)

# 3. validation vs test MAE per model (district, averaged over horizons) - ablation view
piv = met[met.level == "district"].groupby(["model", "split"]).MAE.mean().unstack()[["validation", "test"]]
piv = piv.loc[[m for m in MODELS]]
fig, ax = plt.subplots(figsize=(8, 3.4))
x = np.arange(len(piv))
ax.bar(x - 0.2, piv.validation, 0.38, color="#86b6ef", label="Validation (Dec 2019 - Nov 2022)")
ax.bar(x + 0.2, piv.test, 0.38, color="#2a78d6", label="Test (Dec 2022 - Nov 2025)")
ax.set_xticks(x)
ax.set_xticklabels([NAME[m] for m in piv.index], rotation=20, ha="right", fontsize=8)
ax.set(ylabel="District MAE (cases/month),\nmean of 4 horizons", title="Model comparison: validation vs test")
ax.legend(fontsize=8)
save(fig, "mae_by_model_split.png")

# 4. per-district skill of the selected model on test (h = 1 and 6)
ds = pd.read_csv(M3 / "district_skill_test.csv")
fig, axs = plt.subplots(1, 2, figsize=(10, 5.2), sharey=True)
order = ds[ds.horizon == 1].sort_values("mean_cases").district
for ax, h in zip(axs, (1, 6)):
    g = ds[ds.horizon == h].set_index("district").loc[order]
    ax.barh(range(len(g)), g.skill_pct.clip(-100, 100), color=np.where(g.skill_pct >= 0, "#2a78d6", "#eb6834"))
    ax.axvline(0, color=INK, lw=0.8)
    ax.set(title=f"h = {h}: {NAME[SEL]} vs seasonal naive", xlabel="MAE reduction vs seasonal naive (%)")
axs[0].set_yticks(range(len(order)))
axs[0].set_yticklabels(order, fontsize=7.5)
axs[0].set_ylabel("District (most cases at top)")
save(fig, "district_skill_test.png")

# 5. permutation importance (selected model)
imp = pd.read_csv(M3 / "feature_importance.csv")
fig, axs = plt.subplots(1, 2, figsize=(10, 3.8))
for ax, h in zip(axs, (1, 6)):
    g = imp[imp.horizon == h].sort_values("importance")
    ax.barh(g.feature, g.importance, xerr=g["std"], color="#2a78d6", ecolor=MUTED)
    ax.set(title=f"{NAME[g.model.iloc[0]]}: permutation importance, h = {h}", xlabel="Increase in MAE (log scale) when shuffled")
    ax.tick_params(axis="y", labelsize=7.5)
save(fig, "feature_importance.png")

# 6. interval coverage on test
cov = pd.read_csv(M3 / "interval_coverage_test.csv")
fig, ax = plt.subplots(figsize=(6, 3.2))
for lv, c in (("district", "#2a78d6"), ("national", "#eb6834")):
    g = cov[cov.level == lv].sort_values("horizon")
    ax.plot(g.horizon, g.coverage_80pct * 100, "o-", color=c, label=lv)
ax.axhline(80, color=INK, ls="--", lw=0.9)
ax.annotate("nominal 80%", (12, 80), xytext=(-4, 4), textcoords="offset points", ha="right", fontsize=7.5, color=MUTED)
ax.set(xticks=[1, 3, 6, 12], ylim=(0, 100), xlabel="Forecast horizon (months)", ylabel="Empirical coverage (%)",
       title="80% interval coverage on the test split")
ax.legend(fontsize=8)
save(fig, "interval_coverage_test.png")

# 7. architecture (no graphviz dependency)
fig, ax = plt.subplots(figsize=(11, 4.6))
ax.set_xlim(0, 112); ax.set_ylim(0, 50); ax.axis("off")
boxes = {
    "wer": (2, 36, "Epidemiology Unit WER\nweekly district cases\n(denguedatahub, 2006-2025)", "#eef3fb"),
    "met": (2, 20, "Open-Meteo (ERA5)\ndaily rain / temp / humidity\nper district centre", "#eef3fb"),
    "geo": (2, 4, "geoBoundaries ADM2\ndistrict polygons;\n2012 Census population", "#eef3fb"),
    "pre": (27, 28, "Preprocessing\nname standardisation, Kalmunai->Ampara,\nweekly->monthly, complete months,\nquality report", "#fff4d6"),
    "store": (27, 9, "CSV store\nmonthly_district_full (2007-2025)\nmonthly_district (48-month view)\nweather_monthly_district", "#fff4d6"),
    "eda": (56, 38, "EDA (48 months + full history)\nweather lag correlation", "#eef7ee"),
    "km": (56, 25, "K-means risk tiers\n(silhouette, elbow)", "#eef7ee"),
    "fc": (56, 4, "Forecasting experiment\nnaive, SARIMA, RF, GBM, +/- weather\nexpanding-window back-test\nvalidation -> select, test -> report", "#eef7ee"),
    "dash": (86, 20, "Streamlit dashboard\nrisk map, trends, clusters,\nforecasts + 80% intervals,\nmodel evaluation", "#e3f4e1"),
}
for k, (x, y, t, c) in boxes.items():
    w, hgt = (21, 9) if k in ("wer", "met", "geo") else (23, 8) if k in ("eda", "km") else (24, 11) if k != "fc" else (26, 13)
    ax.add_patch(FancyBboxPatch((x, y), w, hgt, boxstyle="round,pad=0.4", fc=c, ec="#4a6fa5", lw=1))
    ax.text(x + w / 2, y + hgt / 2, t, ha="center", va="center", fontsize=7.6)
    boxes[k] = (x, y, w, hgt)


def arrow(a, b):
    xa, ya, wa, ha = boxes[a]; xb, yb, wb, hb = boxes[b]
    p1 = (xa + wa + 0.6, ya + ha / 2); p2 = (xb - 0.6, yb + hb / 2)
    if a == "pre" and b == "store":
        p1, p2 = (xa + wa / 2, ya - 0.5), (xb + wb / 2, yb + hb + 0.5)
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=10, color=MUTED, lw=1))


for a, b in [("wer", "pre"), ("met", "pre"), ("geo", "store"), ("pre", "store"), ("store", "eda"),
             ("store", "km"), ("store", "fc"), ("eda", "dash"), ("km", "dash"), ("fc", "dash")]:
    arrow(a, b)
save(fig, "architecture_m3.png")
print("figures ->", FIG)
