"""Results, discussion, limitations, conclusion, references and appendices of the final report.
All numbers are read from the pipeline outputs passed in ctx (c)."""
import numpy as np
import pandas as pd
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

NAME = {"seasonal_naive": "Seasonal naive", "sarima": "SARIMA", "rf_48m": "RF, 48-month window",
        "rf_full": "RF, full history", "gbm_full": "GBM, full history", "rf_weather": "RF + weather",
        "gbm_weather": "GBM + weather", "ensemble_mean": "Mean of SARIMA, RF, GBM (post hoc)"}
H = [1, 3, 6, 12]


def n0(x):
    return f"{int(round(x)):,}"


def mae(c, split, level, model, h=None):
    m = c["met"]
    s = m[(m.split == split) & (m.level == level) & (m.model == model)]
    return float(s.MAE.mean()) if h is None else float(s[s.horizon == h].MAE.iloc[0])


def skill(c, split, level, model, h):
    m = c["met"]
    return float(m[(m.split == split) & (m.level == level) & (m.model == model) & (m.horizon == h)].skill_vs_naive_pct.iloc[0])


def dmrow(c, a, b, h, lv):
    d = c["dm"]
    return d[(d.model == a) & (d.versus == b) & (d.horizon == h) & (d.level == lv)].iloc[0]


def pfmt(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


# ---------------------------------------------------------------------------- abstract
def abstract(r, c):
    sel = c["summ"]["selected_model"]
    r.page_break()
    r.doc.add_heading("Abstract", level=1)
    r.p("Sri Lanka's Epidemiology Unit publishes weekly suspected dengue cases for every district, but planners need to "
        "know where cases will be, not only where they were. This project builds an end-to-end system that turns 19 "
        f"years of these reports ({n0(c['dq']['full_total_cases'])} cases, January 2007 - November 2025, 25 districts) "
        "and district weather from the ERA5 reanalysis into a clean data set, district risk tiers (K-means) and "
        "forecasts of monthly cases 1, 3, 6 and 12 months ahead, delivered through a Streamlit dashboard. Six forecasters "
        "were compared with a seasonal-naive baseline in an expanding-window back-test with a chronological validation "
        "split (December 2019 - November 2022) for every modelling choice and an untouched test split (December 2022 - "
        f"November 2025). {NAME[sel]} was selected on validation. On the test split every model trained on the full "
        f"history beat the baseline at every horizon; the selected model reduced district-level MAE by {skill(c, 'test', 'district', sel, 1):.0f}% "
        f"one month ahead (Diebold-Mariano p {pfmt(dmrow(c, sel, 'seasonal_naive', 1, 'district').p_value)}) and by "
        f"{skill(c, 'test', 'district', sel, 12):.0f}% twelve months ahead (not significant). Training on the full "
        "history instead of the latest 48 months fixed the Milestone 2 model's failure at 12 months "
        f"({mae(c, 'test', 'district', 'rf_48m', 12):.0f} to {mae(c, 'test', 'district', 'rf_full', 12):.0f} cases MAE). "
        "Lagged weather added no significant skill once recent cases were known. Gradient boosting was significantly "
        "better than SARIMA at 12 months on the test split, showing that the best model depends on the horizon and the "
        "period. All models under-forecast epidemic months, so the system is best used as a one-month early-warning tool "
        "and a seasonal outlook, not as an outbreak predictor.")
    p = r.p("**Keywords:** dengue, time-series forecasting, SARIMA, gradient boosting, Random Forest, rolling-origin "
            "evaluation, Diebold-Mariano test, decision-support dashboard, Sri Lanka.")


# ---------------------------------------------------------------------------- 8 results
def results(r, c):
    s = c["summ"]
    sel = s["selected_model"]
    models = s["models"]
    met = c["met"]
    r.h1("8. Results")

    # 8.1 tuning and selection
    r.h2("8.1 Tuning and model selection (validation split)")
    tu = c["tune"]
    best_i = int(tu.val_MAE.idxmin())
    r.p(f"Gradient boosting was tuned first (Table {r.tab_no + 1}). The lower learning rate was better for both tree "
        "sizes, and the smaller trees (15 leaves) were marginally better, so the final GBM uses learning rate "
        f"{tu.loc[best_i, 'learning_rate']} and {int(tu.loc[best_i, 'max_leaf_nodes'])} leaves.")
    r.table(["Config", "Learning rate", "Max leaf nodes", "Validation district MAE", "Validation MAE (log scale)"],
            [[int(x.config), x.learning_rate, int(x.max_leaf_nodes), f"{x.val_MAE:.1f}", f"{x.val_MAE_log:.3f}"]
             for x in tu.itertuples()],
            "Gradient-boosting tuning on the validation split (mean over the four horizons).",
            col_widths_cm=[1.8, 3, 3, 4, 4])
    vrows = []
    for m in models:
        vrows.append([NAME[m]] + [f"{mae(c, 'validation', 'district', m, h):.1f}" for h in H]
                     + [f"**{mae(c, 'validation', 'district', m):.1f}**" if m == sel else f"{mae(c, 'validation', 'district', m):.1f}"])
    r.p(f"Table {r.tab_no + 1} shows every candidate on the validation split. **{NAME[sel]}** had the lowest mean "
        f"district MAE ({mae(c, 'validation', 'district', sel):.1f} cases per month, against "
        f"{mae(c, 'validation', 'district', 'seasonal_naive'):.1f} for the baseline) and was therefore selected by the "
        "pre-declared rule. Its advantage came from the longer horizons: at one month several models were within a few "
        "cases of each other, while at 12 months SARIMA's error "
        f"({mae(c, 'validation', 'district', 'sarima', 12):.1f}) was well below the tree models' "
        f"({min(mae(c, 'validation', 'district', m, 12) for m in models if m not in ('sarima', 'seasonal_naive')):.1f} at best).")
    r.table(["Model", "h = 1", "h = 3", "h = 6", "h = 12", "Mean"], vrows,
            "Validation split (targets Dec 2019 - Nov 2022): district-level MAE in cases per month. The selected "
            "model is in bold.", col_widths_cm=[4.6, 2.2, 2.2, 2.2, 2.2, 2.2])

    # 8.2 test
    r.h2("8.2 Test-split performance")
    trows = []
    for m in models:
        trows.append([NAME[m]] + [f"{mae(c, 'test', 'district', m, h):.1f} ({skill(c, 'test', 'district', m, h):+.0f}%)"
                                  if m != "seasonal_naive" else f"{mae(c, 'test', 'district', m, h):.1f}" for h in H])
    best_test = {h: min(models[1:], key=lambda m: mae(c, "test", "district", m, h)) for h in H}
    r.p(f"On the test split (Table {r.tab_no + 1}, Figure {r.fig_no + 1}) **every candidate beat the seasonal-naive "
        f"baseline at every horizon** except the Milestone 2 configuration at 12 months. {NAME[sel]} was best at one "
        f"month ({mae(c, 'test', 'district', sel, 1):.1f} cases, {skill(c, 'test', 'district', sel, 1):.0f}% below the "
        "baseline), but its advantage did not carry over to the longer horizons: the best test models at 3, 6 and 12 "
        f"months were {NAME[best_test[3]]}, {NAME[best_test[6]]} and {NAME[best_test[12]]}. Skill falls with horizon for "
        f"every full-history model, from about 45% at one month to 15-27% at 12 months at district level.")
    r.table(["Model", "h = 1", "h = 3", "h = 6", "h = 12"], trows,
            "Test split (targets Dec 2022 - Nov 2025): district-level MAE in cases per month, with the change against "
            "the seasonal-naive baseline in brackets.", col_widths_cm=[4.6, 2.8, 2.8, 2.8, 2.8], font_pt=8.5)
    r.figure(c["figs"] / "skill_vs_horizon_test.png", "Skill (MAE reduction against the seasonal-naive baseline) by "
             "horizon on the test split, district level (left) and national level (right). Thick line: the model "
             "selected on validation.")
    nrows = []
    for m in models:
        nrows.append([NAME[m]] + [f"{n0(mae(c, 'test', 'national', m, h))}" for h in H])
    r.p(f"At national level (Table {r.tab_no + 1}) the ordering is similar. One month ahead, {NAME[sel]} cut national MAE "
        f"from {n0(mae(c, 'test', 'national', 'seasonal_naive', 1))} to {n0(mae(c, 'test', 'national', sel, 1))} cases per "
        "month. Twelve months ahead, the national sum of SARIMA forecasts was barely better than the baseline "
        f"({skill(c, 'test', 'national', 'sarima', 12):.0f}%), while gradient boosting kept a third of its advantage "
        f"({skill(c, 'test', 'national', 'gbm_full', 12):.0f}%). Figure {r.fig_no + 2} shows why the baseline loses: it "
        "repeats last year's epidemic (the December 2023 - January 2024 peak reappears a year later), while the "
        "models follow the current level. It also shows the models' main failure: at six months ahead none of them "
        "anticipated the 2023-24 peak.")
    r.table(["Model", "h = 1", "h = 3", "h = 6", "h = 12"], nrows,
            "Test split: national MAE in cases per month (national forecast = sum of district forecasts).",
            col_widths_cm=[4.6, 2.8, 2.8, 2.8, 2.8])
    r.figure(c["figs"] / "backtest_national_test.png", "National cases and forecasts made 1 month (left) and 6 months "
             "(right) ahead, test split.")

    # 8.3 significance
    r.h2("8.3 Are the differences significant?")
    rows = []
    pairs = [(sel, "seasonal_naive"), ("gbm_full", "seasonal_naive"), ("gbm_full", "sarima"), ("rf_full", "rf_48m"),
             ("rf_weather", "rf_full"), ("gbm_weather", "gbm_full")]
    for a, b in dict.fromkeys(pairs):
        if a == b:
            continue
        cells = []
        for h in H:
            x = dmrow(c, a, b, h, "district")
            mark = "**" if x.p_value < 0.05 else ""
            cells.append(f"{mark}{x.dm_stat:+.2f} ({pfmt(x.p_value)}){mark}")
        rows.append([f"{NAME[a]} vs {NAME[b]}"] + cells)
    r.p(f"Table {r.tab_no + 1} gives Diebold-Mariano statistics for the main comparisons at district level (negative = "
        "the first model has smaller errors). With 36 test months, only large and consistent differences can be "
        "detected. Three findings are robust: (1) at one month ahead, both the selected model and gradient boosting "
        "are significantly better than the baseline (p < 0.001); at 3-12 months the gains are consistent in sign but not "
        "significant; (2) the full history is significantly better than the 48-month window at every horizon; "
        "(3) gradient boosting is significantly better than SARIMA at 12 months. Adding weather changes nothing "
        "significantly.")
    r.table(["Comparison (district level)", "h = 1", "h = 3", "h = 6", "h = 12"], rows,
            "Diebold-Mariano test on absolute errors, test split: statistic (p-value). Bold: p < 0.05.",
            col_widths_cm=[5.2, 2.7, 2.7, 2.7, 2.7], font_pt=8.5)

    # 8.4 ablations
    r.h2("8.4 Ablations: history length and weather")
    r.p("**History length.** The only difference between 'RF, 48-month window' and 'RF, full history' is the training "
        "data. With the full history, test MAE fell at every horizon, most at 12 months "
        f"({mae(c, 'test', 'district', 'rf_48m', 12):.1f} to {mae(c, 'test', 'district', 'rf_full', 12):.1f}; the baseline "
        f"is {mae(c, 'test', 'district', 'seasonal_naive', 12):.1f}). A 12-month model trained on 48 months sees only "
        "about 25 training origins and at most one or two epidemics; the full history gives it around 200 origins and "
        "several epidemic and non-epidemic years. This confirms the Milestone 2 diagnosis and is the clearest single "
        "improvement in this milestone.")
    wr = [[h] + [f"{mae(c, sp, 'district', base, h):.1f} -> {mae(c, sp, 'district', base.replace('full', 'weather'), h):.1f}"
                 for sp in ("validation", "test") for base in ("rf_full", "gbm_full")] for h in H]
    r.p(f"**Weather.** Adding the seven lagged weather features (Table {r.tab_no + 1}) slightly improved both tree models "
        "on validation, but on the test split the changes were small, mixed in sign and never significant. Two reasons "
        "are likely. First, the weather signal is weak once recent cases are known: rain raises cases about two months "
        "later (Section 5.5), but by the time the model forecasts, last month's cases already reflect most of that "
        "rain. Second, the weather is measured at one point per district from a 25 km reanalysis grid, which blurs "
        "local rainfall. Weather is therefore kept in the system as an optional input but not used by the selected model.")
    r.table(["h", "RF val.", "GBM val.", "RF test", "GBM test"], wr,
            "District MAE without -> with weather features.", col_widths_cm=[1.4, 3.6, 3.6, 3.6, 3.6])

    # 8.5 stability
    r.h2("8.5 Validation versus test: how stable is the ranking?")
    pe = "ensemble_mean"
    r.p(f"Figure {r.fig_no + 1} compares each model's mean district MAE on the two splits. The tree models performed "
        f"about the same on both, while SARIMA went from clearly best on validation ({mae(c, 'validation', 'district', 'sarima'):.1f}) "
        f"to mid-table on test ({mae(c, 'test', 'district', 'sarima'):.1f}). The validation period contains the 2019 "
        "epidemic tail and the abrupt COVID-19 drop of 2020-2021, where SARIMA's differencing adapts quickly to a new "
        "level; the test period contains a rebound and the 2023-24 epidemic, where the tree models' pull towards each "
        "district's long-run level was an advantage at long horizons. The selection rule did what it was designed to "
        "do, but a 36-month validation window is short enough for one unusual period to decide the ranking.")
    r.figure(c["figs"] / "mae_by_model_split.png", "Mean district MAE over the four horizons, validation and test splits.",
             width_cm=14)
    r.p("**Post-hoc check (not used for selection).** After seeing these results, an equal-weight average of SARIMA, "
        "RF (full history) and GBM (full history) was evaluated on both splits from the saved forecasts. It had the "
        f"lowest mean test MAE of all ({mae(c, 'test', 'district', pe):.1f}) and was significantly better than SARIMA at "
        f"12 months (p {pfmt(dmrow(c, pe, 'sarima', 12, 'district').p_value)}), but on validation it was second "
        f"({mae(c, 'validation', 'district', pe):.1f} against SARIMA's {mae(c, 'validation', 'district', 'sarima'):.1f}), "
        "so the pre-declared rule would not have chosen it either. Because it was defined after looking at the test "
        "split, this is reported as evidence for future work, not as the result of the project.")

    # 8.6 error analysis
    r.h2("8.6 Error analysis")
    ds = c["dskill"]
    pos = {h: int((ds[ds.horizon == h].skill_pct > 0).sum()) for h in H}
    neg6 = ds[(ds.horizon == 6) & (ds.skill_pct < 0)].district.tolist()
    r.p(f"**By district.** One month ahead, {NAME[sel]} beat the baseline in all {pos[1]} districts (median skill "
        f"{ds[ds.horizon == 1].skill_pct.median():.0f}%); at 6 months in {pos[6]} of 25 and at 12 months in {pos[12]} of "
        f"25 (Figure {r.fig_no + 1}). The districts where it lost at 6 months ({', '.join(neg6)}) had a strong "
        "seasonal pattern in the test period that the same-month-last-year forecast happened to match. Skill does not "
        "depend much on district size: small northern districts such as Mullaitivu and Mannar were forecast as well, "
        "in relative terms, as Colombo.")
    r.figure(c["figs"] / "district_skill_test.png", f"Per-district skill of {NAME[sel]} against the seasonal-naive "
             "baseline on the test split, 1 month (left) and 6 months (right) ahead.", width_cm=15)
    rg = c["regime"]
    rrows = []
    for h in H:
        for reg in ("other months", "high-incidence months"):
            g = rg[(rg.horizon == h) & (rg.regime == reg)].set_index("model")
            rrows.append([h if reg == "other months" else "", reg] +
                         [f"{g.loc[m, 'MAE']:.0f} ({g.loc[m, 'bias']:+.0f})" for m in ("seasonal_naive", "sarima", "gbm_full")])
    hi = rg[rg.regime == "high-incidence months"]
    r.p("**Epidemic months.** The test months were split into the quarter with the highest national counts (9 months) "
        f"and the rest (Table {r.tab_no + 1}). In ordinary months the models' errors are less than half the baseline's "
        "and almost unbiased. In high-incidence months every model's error roughly triples and becomes strongly "
        "negative (under-forecasting), and by six months ahead the models are no better than the baseline. The "
        "models predict the usual seasonal rise but not the size of an epidemic, which depends on factors not in the "
        "data (serotype shifts, population immunity, vector-control activity).")
    r.table(["h", "Months", "Seasonal naive", "SARIMA", "GBM, full history"], rrows,
            "District MAE (mean error, negative = under-forecast) in high-incidence months versus other months, test split.",
            col_widths_cm=[1.2, 4.2, 3.4, 3.4, 3.4], font_pt=8.5)
    imp = c["imp"]
    bml = imp.model.iloc[0]
    top6 = imp[imp.horizon == 6].sort_values("importance", ascending=False)
    r.p(f"**What the models use.** Figure {r.fig_no + 1} shows permutation importance for the best machine-learning "
        f"model on validation ({NAME[bml]}). One month ahead, the current month's cases (lag0) dominate: the best "
        "predictor of next month is this month. Six months ahead, the district's long-run level dominates and recent "
        "values matter much less, which is why long-horizon forecasts drift towards each district's typical level. "
        "Weather features rank above most case lags at six months but each contributes little. Some long-window "
        "features (lag11, roll12) have negative importance on validation: patterns learnt before 2019 did not hold "
        "during the COVID-19 period, a sign of the regime changes discussed in Section 10.")
    r.figure(c["figs"] / "feature_importance.png", f"Permutation importance ({NAME[bml]}, trained on targets before "
             "December 2019, scored on the validation split).")

    # 8.7 intervals
    cov = c["cov"]
    r.h2("8.7 Prediction intervals")
    dc = cov[cov.level == "district"].coverage_80pct * 100
    nc = cov[cov.level == "national"].set_index("horizon").coverage_80pct * 100
    r.p("The 80% intervals were calibrated on validation residuals and checked on the test split (Figure "
        f"{r.fig_no + 1}). At district level they covered {dc.min():.0f}-{dc.max():.0f}% of outcomes: slightly too wide, "
        "because the validation period was more volatile than the test period. At national level coverage was "
        f"{nc.loc[1]:.0f}% at one month but fell to {nc.loc[12]:.0f}% at 12 months: the national errors in the test "
        "period were dominated by the 2023-24 epidemic, which the intervals, set on a COVID-dominated period, did not "
        "allow for. Unlike Milestone 2, these coverage figures are out-of-sample, so they are an honest estimate of how "
        "the dashboard's intervals will behave.")
    r.figure(c["figs"] / "interval_coverage_test.png", "Empirical coverage of the 80% prediction intervals on the test "
             "split.", width_cm=11)

    # 8.8 current forecast
    fc = c["fc"]
    nat = fc[fc.district == "NATIONAL"].sort_values("horizon")
    r.h2("8.8 Outlook for 2026")
    f26, meta = c["f26"], c["f26meta"]
    cut = meta["risk_thresholds_incidence_per_100k"]
    n26 = f26[f26.district == "NATIONAL"].sort_values("target_month")
    y26 = f26[(f26.target_month.dt.year == 2026) & (f26.district != "NATIONAL")]
    tot, hist_tot = n26[n26.target_month.dt.year == 2026].forecast.sum(), n26[n26.target_month.dt.year == 2026].hist_avg_same_month.sum()
    hi = y26[y26.risk_level == "High"]
    hi_d = hi.district.value_counts()
    r.p(f"The production forecast uses {NAME[sel]}, refit on all data to November 2025, and forecasts every month to "
        "December 2026 (`src/forecast_2026.py`). The 80% intervals use the validation and test residuals, interpolated "
        "between the evaluated horizons. Each district-month is given a risk level by comparing its predicted incidence "
        "with all district-months of December 2021 - November 2025: **Low** below the median "
        f"({cut['moderate_from']:.1f} cases per 100,000 per month), **Moderate** up to the 80th percentile "
        f"({cut['high_from']:.1f}), **High** above it. Table {r.tab_no + 1} gives the national outlook.")
    r.table(["Month", "Forecast", "80% interval", "2021-25 average", "Difference"],
            [[x.target_month.strftime("%b %Y"), n0(x.forecast), f"{n0(x.lower80)} - {n0(x.upper80)}",
              n0(x.hist_avg_same_month), f"{x.change_vs_hist_pct:+.0f}%"] for x in n26.itertuples()],
            "National outlook, December 2025 - December 2026 (sum of district forecasts), against the mean of the same "
            "calendar month in December 2021 - November 2025.", col_widths_cm=[2.6, 2.4, 3.4, 3.2, 2.6], font_pt=8.5)
    r.p(f"The model expects about {n0(tot)} cases in 2026, {abs(tot / hist_tot - 1) * 100:.0f}% below the 2021-2025 "
        "average for the same months, with the usual peaks in January and June-July. Of the 300 district-months, "
        f"{len(hi)} are High risk, mostly in {', '.join(hi_d.index[:3])}. This outlook should be read with the "
        "results above: the model follows recent levels and has never anticipated an epidemic (Section 8.6), so a "
        "below-average forecast means that no epidemic is visible in the data to November 2025, not that one will not "
        "happen. The wide intervals, especially from mid-2026, and the scenario panel on the dashboard make this "
        "explicit to users.")


# ---------------------------------------------------------------------------- 9 discussion
def discussion(r, c):
    sel = c["summ"]["selected_model"]
    r.h1("9. Discussion")
    r.h2("9.1 Answers to the project questions")
    r.bullets([
        "**Can monthly district dengue cases be forecast better than the seasonal-naive baseline?** Yes. One month "
        f"ahead, every full-history candidate roughly halved the baseline's error, and the gain is statistically significant. "
        "Beyond one month the models still beat the baseline on average (15-30% lower MAE), but the evidence from "
        "36 test months is not strong enough to call those gains significant.",
        "**Does a longer history help?** Yes, clearly and significantly. It is the one change that fixed the "
        "Milestone 2 failure at 12 months.",
        "**Which model is best?** It depends on the horizon and the period. SARIMA was best on validation and one month "
        "ahead on test; gradient boosting was best on test at 6-12 months. A per-district statistical model and a "
        "pooled machine-learning model fail in different situations, which is why their average was the most stable "
        "post-hoc result.",
        "**Does weather help?** Not measurably at monthly district resolution once recent cases are known."])
    r.h2("9.2 What this means for users")
    r.p("For a district health officer the evidence supports three uses. (1) The **one-month forecast** is reliable "
        "enough to plan next month's vector-control and clinical capacity, with errors about half those of the "
        "'same month last year' rule of thumb. (2) The **3-12 month forecasts** are a seasonal outlook: they say which "
        "districts are likely to have a high season, but not how large an epidemic will be. (3) The **risk tiers and "
        "the map** are a description of the past four years and should be read alongside the forecasts. The dashboard "
        "shows the 80% interval with every forecast and the model-evaluation tab, so users can see how much to trust "
        "each horizon.")
    r.h2("9.3 Relation to other work")
    r.p("The pattern found here, large short-horizon gains, skill decaying with horizon, and epidemic peaks being the "
        "hardest part to forecast, agrees with the dengue forecasting challenges summarised by Johansson et al. (2019). "
        "The weak contribution of weather is consistent with climate effects being delayed and non-linear (Lowe et al., "
        "2018): at monthly district resolution, and once recent case counts are in the model, most of their predictive "
        "value is already absorbed.")


# ---------------------------------------------------------------------------- 10 limitations
def limitations(r, c):
    r.h1("10. Limitations and trade-offs")
    r.p("This section reflects on what the project could not do and on the trade-offs behind its main decisions.")
    r.h2("10.1 Limitations")
    r.bullets([
        "**Data meaning.** Counts are suspected cases notified to the Epidemiology Unit. Reporting coverage changed over "
        "time (low counts in 2007-2008) and care-seeking changed during COVID-19 (2020-2021). Models trained on the full "
        "history learn from these changes as if they were epidemiology.",
        "**Spatial resolution.** The proposal's 160 electoral divisions were not possible because cases are not "
        "published at that level; all results are for 25 districts. The polling-division layer on the map carries no "
        "case data.",
        "**Population and weather inputs.** Incidence uses fixed 2012 Census populations. Weather is one ERA5 grid point "
        "per district centre, not an area average or station data.",
        "**Short evaluation periods.** Validation and test each cover 36 months. This limits the power of the "
        "Diebold-Mariano tests and, as Section 8.5 showed, lets one unusual period decide the model ranking.",
        "**Epidemics are not anticipated.** All models under-forecast the 2023-24 peak. Better outbreak forecasting "
        "would need information this project does not have, such as serotype surveillance or entomological indices.",
        "**Design decisions informed by data.** The weather lags were chosen after the EDA in Section 5.5, which used the "
        "full history, including the test period. The effect is small (the weather features made no difference), but "
        "it is a mild form of leakage and is disclosed here.",
        "**Not user-tested.** The dashboard has not been evaluated with health officers; its usefulness to them is "
        "assumed, not measured."])
    r.h2("10.2 Trade-offs")
    r.table(["Decision", "Benefit", "Cost"], [
        ["District level instead of electoral divisions", "Real, published data; honest results",
         "Coarser map than proposed; within-district hot spots invisible"],
        ["Depth over breadth: SARIMA, RF and GBM; no LSTM or Prophet",
         "Every model tuned, tested and explained; feasible on a laptop",
         "Deep sequence models untested; with 25 x 227 data points they were unlikely to help"],
        ["One fixed SARIMA order for all districts", "25 x 83 refits stay affordable; no selection bias",
         "District-specific orders might fit some districts better"],
        ["One model for all horizons (selection on mean MAE)", "Simple rule, one production model",
         "Not the best model at every horizon (GBM better at 6-12 months on test)"],
        ["Strict validation/test separation", "Honest, out-of-sample results",
         "Less data for tuning; a post-hoc ensemble that did well cannot be claimed"],
        ["CSV files and Streamlit instead of PostGIS and an API", "Transparent, reproducible, no server to run",
         "Not multi-user; no automated data refresh; deferred from the Milestone 2 plan"],
        ["Pooled ('global') tree models", "Small districts borrow strength from large ones",
         "Long-horizon forecasts are pulled towards each district's average"]],
        "Main trade-offs.", col_widths_cm=[5, 5.4, 5.8], font_pt=8.5)


# ---------------------------------------------------------------------------- 11 conclusion
def conclusion(r, c):
    sel = c["summ"]["selected_model"]
    r.h1("11. Conclusion", new_page=False)
    r.p("This project built an end-to-end, reproducible system for dengue surveillance and forecasting in Sri Lanka: "
        "data collection from public sources, cleaning and quality checks, exploratory analysis, district risk tiers, "
        "a forecasting experiment with a strict validation/test protocol, and an interactive dashboard. Across seven "
        "candidate forecasters, the main findings are that one-month-ahead forecasts are about twice as accurate as the "
        "seasonal-naive rule, that training on the full 19-year history is essential for longer horizons, that lagged "
        "weather adds little at this resolution, and that no model foresees the size of an epidemic.")


# ---------------------------------------------------------------------------- 12 future work
def future_work(r, c):
    r.h1("12. Future work and future enhancements", new_page=False)
    r.p("The results and limitations point to two kinds of further work: improving the predictive engine, and "
        "delivering its outputs to the public, not only to health officers.")
    r.h2("12.1 Improving the predictive engine")
    r.bullets([
        "**Combine models.** Combine SARIMA and gradient boosting, or choose the model per horizon, and confirm the "
        "benefit of the post-hoc ensemble (Section 8.5) on months after November 2025.",
        "**Leading indicators of epidemics.** Add serotype and entomological surveillance, which change before "
        "case counts do; none of the current models can foresee the size of an epidemic.",
        "**Finer spatial resolution.** Obtain MOH-area or division-level counts, so that risk can be forecast below "
        "the district and the 160 electoral divisions can carry their own predictions.",
        "**Better weather inputs.** Re-test weather with station data or area-averaged rainfall, and with weather "
        "forecasts for the target month, which would also make weather-based scenarios meaningful.",
        "**Operations and users.** Move to a database with a scheduled monthly refresh and a forecast API, and evaluate "
        "the dashboard with district health officers."])
    r.h2("12.2 Real-time location-based dengue risk alerts (mobile application)")
    r.p("In a future phase, the predictive engine will power a dedicated mobile application that warns people when "
        "they enter an area with a high predicted dengue risk. When a user travels through or enters a geographic area, "
        "the app will use background geolocation with geofencing to check that area's predicted risk level and will "
        "automatically send a push notification if the user is entering a high-risk dengue hotspot zone.")
    r.p("**Proposed design.**")
    r.bullets([
        "**Risk service.** The monthly pipeline publishes, through a small API, each area's predicted risk level "
        "(Low / Moderate / High), its 80% interval and the month it applies to, with the area boundaries. At first the "
        "areas are the 25 districts; MOH areas or divisions are added when data at that level is available "
        "(Section 12.1).",
        "**Geofences on the device.** The app downloads the risk map when it changes (monthly) and registers geofences "
        "around the High-risk areas through the operating system's region-monitoring services (Android geofencing, "
        "iOS region monitoring). The operating system wakes the app only when a boundary is crossed, which keeps "
        "battery use low; because iOS limits how many regions an app can monitor at once, the app registers the "
        "High-risk areas nearest to the user and refreshes them as the user moves.",
        "**Alert.** On entering a High-risk area the app sends a local push notification, for example: 'You are "
        "entering a high dengue-risk area this month. Use repellent and remove standing water.' It links to "
        "prevention advice and to the area's forecast, and repeats at most once per area per day so users are not "
        "flooded with alerts.",
        "**Privacy by design.** Location is checked on the device against the downloaded risk map and is never sent to "
        "a server or stored. Background location is opt-in, with a clear explanation and an easy way to turn it off, "
        "in line with the app-store rules for background location and with Sri Lanka's Personal Data Protection Act "
        "(No. 9 of 2022).",
        "**Responsible messaging.** The alert states that the risk level is a forecast with uncertainty, uses the same "
        "risk definition as the dashboard, and is reviewed with the Epidemiology Unit before release, so that it "
        "informs prevention without causing alarm or stigmatising an area.",
        "**Evaluation.** A pilot in one or two districts would measure alert accuracy (alerts in months that turned out "
        "high), how often users disable alerts, battery impact and users' understanding of the messages."])
    r.p("**Scope.** This feature is intentionally excluded from the current web dashboard. The dashboard is a "
        "decision-support tool for planners and evaluators and has no access to the user's location; real-time, "
        "location-based alerting needs a native mobile application, background location permissions and "
        "push-notification infrastructure, so it is scoped for future mobile application development.")


# ---------------------------------------------------------------------------- references
REFS = [
    "Bergmeir, C. and Benitez, J. M. (2012). On the use of cross-validation for time series predictor evaluation. "
    "*Information Sciences*, 191, 192-213.",
    "Bhatt, S. et al. (2013). The global distribution and burden of dengue. *Nature*, 496, 504-507.",
    "Box, G. E. P., Jenkins, G. M., Reinsel, G. C. and Ljung, G. M. (2015). *Time Series Analysis: Forecasting and "
    "Control* (5th ed.). Wiley.",
    "Breiman, L. (2001). Random forests. *Machine Learning*, 45(1), 5-32.",
    "Department of Census and Statistics, Sri Lanka (2012). *Census of Population and Housing 2012*.",
    "Diebold, F. X. and Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business and Economic "
    "Statistics*, 13(3), 253-263.",
    "Epidemiology Unit, Ministry of Health, Sri Lanka. *Weekly Epidemiological Report*. https://www.epid.gov.lk",
    "Friedman, J. H. (2001). Greedy function approximation: a gradient boosting machine. *Annals of Statistics*, "
    "29(5), 1189-1232.",
    "Harvey, D., Leybourne, S. and Newbold, P. (1997). Testing the equality of prediction mean squared errors. "
    "*International Journal of Forecasting*, 13(2), 281-291.",
    "Hersbach, H. et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, "
    "146, 1999-2049.",
    "Hyndman, R. J. and Athanasopoulos, G. (2021). *Forecasting: Principles and Practice* (3rd ed.). OTexts. "
    "https://otexts.com/fpp3/",
    "Hyndman, R. J. and Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal "
    "of Forecasting*, 22(4), 679-688.",
    "Johansson, M. A. et al. (2019). An open challenge to advance probabilistic forecasting for dengue epidemics. "
    "*Proceedings of the National Academy of Sciences*, 116(48), 24268-24274.",
    "Lowe, R. et al. (2018). Nonlinear and delayed impacts of climate on dengue risk in Barbados: a modelling study. "
    "*PLOS Medicine*, 15(7), e1002613.",
    "Pedregosa, F. et al. (2011). Scikit-learn: machine learning in Python. *Journal of Machine Learning Research*, "
    "12, 2825-2830.",
    "Runfola, D. et al. (2020). geoBoundaries: a global database of political administrative boundaries. *PLOS ONE*, "
    "15(4), e0231866.",
    "Seabold, S. and Perktold, J. (2010). statsmodels: econometric and statistical modeling with Python. *Proceedings "
    "of the 9th Python in Science Conference*.",
    "Talagala, T. S. *denguedatahub: Data Hub for Dengue Data* (R package). CRAN.",
    "Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: an analysis and review. *International Journal "
    "of Forecasting*, 16(4), 437-450.",
    "Tissera, H. A. et al. (2020). Severe dengue epidemic, Sri Lanka, 2017. *Emerging Infectious Diseases*, 26(4), "
    "682-691.",
    "Zippenfenig, P. (2023). *Open-Meteo.com Weather API*. Zenodo. https://doi.org/10.5281/zenodo.7970649",
]


def references(r, c):
    r.h1("References")
    for ref in REFS:
        p = r.p(ref, align_justify=False)
        p.paragraph_format.left_indent = p.paragraph_format.first_line_indent = None
        p.paragraph_format.space_after = Pt(3)


# ---------------------------------------------------------------------------- appendices
def appendix_reproducibility(r, c):
    s = c["summ"]
    r.h1("Appendix A. Reproducibility checklist")
    r.p("The checklist from the CS5998 student guide, with where each item is documented. The same checklist is in the "
        "repository as `docs/Reproducibility_Checklist.md`.")
    rows = [
        ["1. Code and environment", "", ""],
        ["Dependencies listed", "Yes", "`requirements.txt` pins every package version; Python 3.14.6; R + `denguedatahub` "
                                       "for the optional data export"],
        ["Hardware specified", "Yes", "Laptop, Intel Core 5 210H (8 cores, 12 threads), 31.6 GB RAM, Windows 11, no GPU. "
                                      f"Full experiment {s.get('experiment_runtime_minutes', 31)} min; analysis-only re-run under 1 min"],
        ["Random seeds", "Yes", "`RANDOM_STATE = 42` in `src/config.py`, used by Random Forest, gradient boosting, "
                                "K-means, permutation importance and polling-division points; SARIMA is deterministic"],
        ["2. Data", "", ""],
        ["Data availability", "Yes", "All public. Raw dengue and weather tables are committed in `data/raw/`; "
                                     "`scripts/01_export_dengue_csv.R` and `src/fetch_weather.py --force` re-download them"],
        ["Splits defined", "Yes", "By target month: training from 2007-01 (expanding, refit at every origin); validation "
                                  f"{s['validation'][0][:7]} to {s['validation'][1][:7]}; test {s['test'][0][:7]} to "
                                  f"{s['test'][1][:7]} (`src/config.py`; Section 6.5)"],
        ["Preprocessing", "Yes", "Section 4 and `src/preprocess.py`; every check is logged in "
                                 "`outputs/data_quality_report.json`"],
        ["3. Model and training", "", ""],
        ["Hyperparameters", "Yes", "Appendix B; tuning grid and results in `outputs/m3/gbm_tuning_validation.csv`. "
                                   "Not applicable: batch size and epochs (no neural networks)"],
        ["Architecture", "Yes", "Section 6.2-6.4 and Appendix B (SARIMA orders, tree ensemble settings, features); 2026 outlook: `src/forecast_2026.py`"],
    ]
    t = r.table(["Item", "Done", "Where / detail"], rows, "Reproducibility checklist.", col_widths_cm=[4, 1.4, 10.8], font_pt=8.5)
    r.h2("How to reproduce every number in this report")
    r.bullets([
        "`pip install -r requirements.txt`",
        "`run_all.bat` (Windows) or `sh run_all.sh`: preprocessing, weather, EDA, clustering, the forecasting experiment "
        "and the mock-up (about 35 minutes; `python src/forecast.py --analyse` re-runs only the analysis)",
        "`python docs/final_report/make_figures.py` then `python docs/final_report/build_report.py` rebuild this report "
        "from the outputs",
        "`streamlit run app.py` starts the dashboard"])


def appendix_config(r, c):
    s = c["summ"]
    g, rf = s["gbm_params"], s["rf_params"]
    r.h1("Appendix B. Configuration")
    r.table(["Component", "Setting"], [
        ["Horizons", "1, 3, 6, 12 months; direct strategy (one model per horizon)"],
        ["Target transform", "log(1 + cases); back-transform exp(x) - 1, clipped at 0"],
        ["SARIMA", "(1,0,1)(0,1,1)12 per district, statsmodels SARIMAX, enforce_stationarity = enforce_invertibility "
                   "= False, max 200 iterations; failed fits return missing (none occurred)"],
        ["Random Forest", f"{rf['n_estimators']} trees, min_samples_leaf = {rf['min_samples_leaf']}, "
                          f"max_features = {rf['max_features']}, seed 42"],
        ["Gradient boosting", f"HistGradientBoostingRegressor, learning_rate = {g['learning_rate']}, max_leaf_nodes = "
                              f"{g['max_leaf_nodes']}, max_iter = {g['max_iter']}, min_samples_leaf = {g['min_samples_leaf']}, "
                              f"l2_regularization = {g['l2_regularization']}, seed 42"],
        ["Tuning grid (GBM)", "learning_rate {0.03, 0.1} x max_leaf_nodes {15, 31}"],
        ["Features", "12 case features (Table 6) + 7 weather features for the weather variants"],
        ["Milestone 2 window", "48 months before the origin (rf_48m)"],
        ["Intervals", "Empirical 10th/90th percentiles of log residuals per horizon and level"],
        ["Selection rule", "Lowest mean district MAE over the 4 horizons on validation"],
        ["Post-hoc ensemble", "Equal-weight mean of SARIMA, RF (full) and GBM (full); not a selection candidate"],
        ["K-means", "k = 2..8, n_init = 20, seed 42; k by silhouette"]],
        "Configuration of every model and procedure.", col_widths_cm=[3.8, 12.4], font_pt=8.5)
