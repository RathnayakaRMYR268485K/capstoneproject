"""Text of the final report. Each function writes one part; numbers come from ctx (pipeline outputs)."""
import numpy as np
import pandas as pd
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

from results_text import (abstract, results, discussion, limitations, conclusion,  # noqa: F401
                          future_work, references, appendix_reproducibility, appendix_config)

NAME = {"seasonal_naive": "Seasonal naive", "sarima": "SARIMA", "rf_48m": "RF, 48-month window",
        "rf_full": "RF, full history", "gbm_full": "GBM, full history", "rf_weather": "RF + weather",
        "gbm_weather": "GBM + weather"}


def n0(x):
    return f"{int(round(x)):,}"


# ---------------------------------------------------------------------------- front matter
# Paste the YouTube link of the final demonstration video here once it is uploaded.
DEMO_URL = "https://youtu.be/6q6WhrmIYFo"


def title_page(r, c):
    d = r.doc
    for _ in range(5):
        d.add_paragraph()
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Forecasting Monthly Dengue Cases Dashboard in Sri Lanka's Districts"); run.bold = True; run.font.size = Pt(22)
    run.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("A surveillance, risk-tiering and forecasting dashboard,\nwith a comparative evaluation of "
                    "statistical, machine-learning and weather-informed models")
    run.font.size = Pt(13)
    for _ in range(3):
        d.add_paragraph()
    for line, size, bold in (("Final Report - Milestone 3 (Final Submission)", 12, True),
                             ("CS5998 Capstone Project, Master of Data Science and Artificial Intelligence", 11, False),
                             ("", 11, False),
                             ("R. M. Y. R. Rathnayaka (268485K)", 12, True),
                             ("", 11, False),
                             ("Code and system: https://github.com/RathnayakaRMYR268485K/capstoneproject", 10.5, False),
                             ("Final demonstration video: " + (DEMO_URL or "docs/demo/Milestone3_Demo.mp4 in the repository"), 10.5, False),
                             ("Milestone 2 demo video: https://youtu.be/VRI8qsCrZmM", 10.5, False),
                             ("December 2026", 11, False)):
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(line); run.font.size = Pt(size); run.bold = bold


def contents(r, c):
    r.page_break()
    r.doc.add_paragraph().add_run("Contents").bold = True
    r.toc()


# ---------------------------------------------------------------------------- 1 introduction
def introduction(r, c):
    dq = c["dq"]
    r.h1("1. Introduction")
    r.h2("1.1 Problem")
    r.p("Dengue is a mosquito-borne viral infection and one of Sri Lanka's most persistent public-health problems. "
        "Every district reports cases every year, and transmission rises and falls with the two monsoons, but the size "
        "of each season varies widely: the 2017 epidemic produced about "
        f"{n0(c['yearly'].set_index('year').loc[2017, 'cases'])} notified cases, roughly five times a typical year in "
        "this data. Prevention resources such as vector-control teams, fogging, public messaging and hospital beds have "
        "to be planned weeks to months ahead, district by district.")
    r.p("The Epidemiology Unit of the Ministry of Health publishes weekly suspected-case counts for each district in its "
        "Weekly Epidemiological Reports. These are reported after the fact: they say where cases *were*, not where they "
        "are likely to be next month or next season. This project turns that public data into an end-to-end system that "
        "cleans and stores it, describes the current situation, groups districts by risk profile and forecasts cases "
        "1, 3, 6 and 12 months ahead, with a measured level of uncertainty, behind an interactive dashboard.")
    r.h2("1.2 Objectives")
    r.bullets([
        "Build a reproducible pipeline from the published weekly reports to a clean district x month data set.",
        "Describe spatial and temporal patterns, and group the 25 districts into risk tiers.",
        "Forecast monthly cases per district at horizons of 1, 3, 6 and 12 months, and quantify uncertainty with "
        "80% prediction intervals.",
        "Compare a seasonal-naive baseline with statistical (SARIMA) and machine-learning (Random Forest, gradient "
        "boosting) forecasters under a leakage-free, chronological evaluation, and test whether lagged weather adds skill.",
        "Deliver the results through a dashboard that a district health officer could use."])
    r.h2("1.3 Scope as bounded choices")
    r.p("Following the capstone guide, the project scope is fixed by four bounded choices (Table 1).")
    r.table(["Dimension", "Choice in this project"], [
        ["Problem type", "Prediction: multi-horizon forecasting of monthly case counts; plus unsupervised risk grouping"],
        ["Data type", "Time series (district x month panel), with spatial boundaries and weather covariates"],
        ["Technique category", "Statistical time-series models (SARIMA), machine learning (Random Forest, gradient "
                               "boosting), clustering (K-means)"],
        ["System context", "End-to-end pipeline and decision-support dashboard, evaluated by a comparative experiment"]],
        "Project scope as bounded choices.", col_widths_cm=[4, 12])
    r.h2("1.4 What Milestone 3 adds")
    r.p("Milestone 2 delivered the pipeline, EDA, clustering, a seasonal-naive baseline, a Random Forest trained on the "
        "latest 48 months, and the dashboard. Its main weakness was that the Random Forest could not beat the baseline "
        "12 months ahead, which was traced to the short training window. Milestone 3 (i) trains on the full "
        f"{dq['full_start'][:4]}-{dq['full_end'][:4]} history ({dq['full_n_months']} months), (ii) adds SARIMA and gradient "
        "boosting as candidates, (iii) adds lagged rainfall, temperature and humidity for every district, and (iv) replaces "
        "the single back-test with a validation split for all choices and a separate, untouched test split for the "
        "reported results, with significance tests and an error analysis.")
    r.h2("1.5 Structure of this report")
    r.p("Section 2 reviews background and related work. Sections 3 and 4 describe the data and preprocessing, and "
        "Section 5 the exploratory analysis and risk clusters. Section 6 sets out the forecasting methods and the "
        "evaluation protocol, and Section 7 the system architecture and dashboard. Section 8 reports the results, "
        "Section 9 discusses them, and Section 10 reflects on limitations and trade-offs. Section 11 concludes, and Section 12 sets out future work, including a planned mobile alert app. "
        "Appendix A is the reproducibility checklist and Appendix B lists every configuration value.")


# ---------------------------------------------------------------------------- 2 background
def background(r, c):
    r.h1("2. Background and related work")
    r.h2("2.1 Dengue in Sri Lanka")
    r.p("Dengue is transmitted mainly by *Aedes aegypti* and *Aedes albopictus* mosquitoes and is now among the most "
        "widespread arboviral diseases worldwide (Bhatt et al., 2013). In Sri Lanka it is a notifiable disease: "
        "suspected cases are reported to the Epidemiology Unit, which publishes weekly counts by district. Transmission "
        "is year-round but peaks after the south-west monsoon (around June-July) and the north-east monsoon (around "
        "December-January). The 2017 epidemic was the largest on record and was associated with a shift in the "
        "dominant virus serotype (Tissera et al., 2020). Notified counts are suspected cases and depend on care-seeking "
        "and reporting practice, so they measure reported burden rather than true infection.")
    r.h2("2.2 Forecasting approaches")
    r.p("Three families of methods are common for disease-count forecasting. **Benchmarks** such as the seasonal-naive "
        "forecast (the same month last year) are simple but must be beaten for a model to be useful (Hyndman and "
        "Athanasopoulos, 2021). **Statistical time-series models**, notably seasonal ARIMA (Box et al., 2015), model "
        "autocorrelation and seasonality explicitly and give well-understood forecasts for a single series. "
        "**Machine-learning regressors** such as Random Forests (Breiman, 2001) and gradient boosting (Friedman, 2001) "
        "learn non-linear relationships from lagged values and covariates and can be trained on many related series "
        "together ('global' or pooled models), which shares information across districts.")
    r.p("Climate drives mosquito breeding and virus replication, so rainfall and temperature, usually lagged by one "
        "to several months, are widely used as predictors of dengue (Lowe et al., 2018). Their added value over recent "
        "case counts is, however, an empirical question that depends on location, horizon and data quality; open "
        "forecasting challenges for dengue have found that well-tuned statistical and ensemble models are hard to beat "
        "and that skill falls quickly with horizon (Johansson et al., 2019).")
    r.h2("2.3 Evaluating forecasts")
    r.p("Forecast evaluation for time series must respect time order: models are refit at successive origins using only "
        "past data (rolling-origin or time-series cross-validation), rather than random train-test splits (Tashman, "
        "2000; Bergmeir and Benitez, 2012). Scale-dependent errors such as MAE are preferred to percentage errors when "
        "some series are small, because MAPE explodes near zero (Hyndman and Koehler, 2006). To decide whether one "
        "forecaster is genuinely better than another, rather than lucky over a short test period, the Diebold-Mariano "
        "test compares their loss series (Diebold and Mariano, 1995), with the small-sample correction of Harvey, "
        "Leybourne and Newbold (1997). This project follows all three practices.")


# ---------------------------------------------------------------------------- 3 data
def data(r, c):
    dq = c["dq"]
    r.h1("3. Data")
    r.h2("3.1 Sources")
    r.table(["Data", "Source and access", "Coverage", "Use"], [
        ["Dengue cases", "Epidemiology Unit, Ministry of Health, Weekly Epidemiological Reports; compiled in the open "
                         "`denguedatahub` R package and exported by `scripts/01_export_dengue_csv.R`",
         "Weekly, 26 health districts, Dec 2006 - Dec 2025", "Target variable, lags"],
        ["Weather", "Open-Meteo Historical Weather API (ERA5 reanalysis), free, no key; `src/fetch_weather.py`",
         "Daily, 25 district centres, Dec 2006 - Nov 2025", "Lagged rainfall, temperature, humidity"],
        ["Boundaries", "geoBoundaries LKA ADM2 (CC BY 4.0)", "25 district polygons", "Dashboard map"],
        ["Population", "2012 Census of Population and Housing (Department of Census and Statistics)",
         "25 districts", "Incidence per 100,000"]],
        "Data sources. All are public; both raw tables are committed to the repository.",
        col_widths_cm=[2.4, 7.0, 3.8, 3.2], font_pt=8.5)
    r.h2("3.2 Dengue case data")
    r.p(f"The raw file has {n0(dq['raw_rows'])} weekly rows: one row per health district per epidemiological week, with "
        "the week's start and end dates and the number of suspected cases. There are 26 health districts because "
        "Kalmunai, a health district carved out of Ampara, is reported separately. The data covers the last weeks of "
        f"2006 to mid-December 2025. After aggregation there are {dq['full_n_months']} complete months "
        f"({dq['full_start'][:7]} to {dq['full_end'][:7]}) and {n0(dq['full_total_cases'])} cases in total.")
    r.p("**Scope change agreed at Milestone 2.** The project definition proposed a risk map of Sri Lanka's 160 "
        "electoral (polling) divisions. Dengue counts are collected and published only by district and by Medical Officer "
        "of Health (MOH) area, and MOH areas do not align with polling divisions, so all modelling is at district level "
        "(25 districts). The dashboard nevertheless places the correct number of polling-division points inside each "
        "district, ready for division-level data if it becomes available.")
    r.h2("3.3 Weather data")
    r.p("For each district centre, daily total precipitation, mean 2 m air temperature and mean relative humidity were "
        "downloaded for December 2006 to November 2025 (6,940 days x 25 districts) and aggregated to monthly rainfall "
        "total, rainy days (>= 1 mm), mean temperature and mean humidity. The data come from the ERA5 reanalysis "
        "(Hersbach et al., 2020) through the Open-Meteo API (Zippenfenig, 2023). Reanalysis is gridded (about 25 km) and "
        "taken at one point per district, so it represents the district's weather approximately rather than "
        "station-exactly. There were no missing values.")
    r.h2("3.4 Data quality")
    r.table(["Check", "Result"], [
        ["Raw weekly rows", n0(dq["raw_rows"])],
        ["Unrecognised district names", n0(dq["unmapped_district_rows"])],
        ["Invalid dates / missing case values / negative values",
         f"{dq['bad_date_rows']} / {dq['missing_cases']} / {dq['negative_cases']}"],
        ["True duplicate district-weeks", n0(dq["true_duplicate_rows"])],
        ["Kalmunai rows merged into Ampara", n0(dq["kalmunai_rows_merged_into_ampara"])],
        ["Incomplete months dropped", ", ".join(m[:7] for m in dq["incomplete_months_dropped"])],
        ["Imputed district-months (full history)", n0(dq["imputed_district_months_full"])],
        ["Final forecasting table", f"25 districts x {dq['full_n_months']} months = {25 * dq['full_n_months']:,} rows"],
        ["Surveillance window (dashboard, EDA, clusters)",
         f"{dq['window_start'][:7]} to {dq['window_end'][:7]}, {n0(dq['total_cases_in_window'])} cases"]],
        "Data-quality report (`outputs/data_quality_report.json`).", col_widths_cm=[8.5, 7.5])


# ---------------------------------------------------------------------------- 4 preprocessing
def preprocessing(r, c):
    r.h1("4. Preprocessing", new_page=False)
    r.p("Preprocessing (`src/preprocess.py`) turns the weekly reports into a complete district x month table. Each step "
        "is deterministic and logged in the data-quality report.")
    r.bullets([
        "**Standardise names.** District names are normalised to letters only and mapped to the 25 official districts "
        "(for example 'Hambanthota' to Hambantota and 'NuwaraEliya' to Nuwara Eliya); unmapped names would be counted.",
        "**Merge Kalmunai into Ampara**, so health districts match the 25 administrative districts used by the "
        "boundary, population and weather data.",
        "**Validate values.** Dates are parsed, case counts checked for missing and negative values, and duplicate "
        "district-weeks summed.",
        "**Weekly to monthly.** Each week is assigned to the month containing its mid-week date (start + 3 days). "
        "Milestone 3 changed this from a fixed 7-day grid to each row's own date, because two irregular source weeks "
        "in 2009 (6 and 8 days long) shifted the grid and created 125 spurious 'missing' weeks over the full history.",
        "**Keep complete months only.** A month is kept when every district reports at least four weeks in it; this "
        "drops December 2006 and December 2025, which are only partly covered.",
        "**Derive incidence** per 100,000 from the 2012 Census population.",
        "**Two outputs.** The full history (2007-2025) feeds the forecasting experiment; the latest 48 months feed the "
        "surveillance views (EDA, clustering and dashboard map), as specified in the project definition."], numbered=True)
    r.p("Forecasting models are trained on log(1 + cases). The log transform stabilises the variance (district monthly "
        "counts range from single digits to several thousand) and makes multiplicative seasonal swings additive; "
        "forecasts are transformed back with exp(x) - 1 and clipped at zero. Tree models need no further scaling; "
        "K-means features are log-scaled and standardised (Section 5.4).")


# ---------------------------------------------------------------------------- 5 EDA
def eda(r, c):
    y = c["yearly"].set_index("year")["cases"]
    top3 = y.nlargest(3)
    es = c["edasum"].set_index("district")
    prov = c["prov"].set_index("province")["cases"]
    wc = c["wcorr"]
    rain = wc[wc.variable == "rainfall (log)"].set_index("lag")["corr"]
    temp = wc[wc.variable == "mean temperature"].set_index("lag")["corr"]
    r.h1("5. Exploratory data analysis")
    r.h2("5.1 Long-term pattern, 2007-2025")
    r.p(f"National notified cases rose from about {n0(y.loc[2007])} in 2007 to tens of thousands a year from 2009 "
        f"onwards (Figure {r.fig_no + 1}). Three epidemic years stand out: {top3.index[0]} ({n0(top3.iloc[0])} cases), "
        f"{top3.index[1]} ({n0(top3.iloc[1])}) and {top3.index[2]} ({n0(top3.iloc[2])}). 2020-2021 were unusually low, "
        "which coincides with COVID-19 mobility restrictions and changes in care-seeking and reporting. The low counts "
        "in 2007-2008 most likely reflect lower reporting coverage in the early reports rather than less dengue. This "
        "matters for modelling: a model trained on the full history sees regime changes, and a model trained only on "
        "recent years sees very few epidemics.")
    r.figure(c["ofigs"] / "09_yearly_totals_full.png", "National notified dengue cases per year, 2007-2025 "
             "(2025 covers January-November).")
    r.h2("5.2 Seasonality")
    r.p(f"Averaged over 2007-2024, the share of a year's cases falling in each calendar month shows two peaks: a main "
        "peak in June-July after the south-west monsoon and a second one in December-January after the north-east "
        f"monsoon (Figure {r.fig_no + 1}). The band (+/-1 standard deviation across years) is wide: peak timing is "
        "stable, but peak size is not, which is why a same-month-last-year forecast is a reasonable baseline in "
        "ordinary years and a poor one right after an epidemic year.")
    r.figure(c["ofigs"] / "10_seasonal_profile_full.png", "Seasonal profile: mean percentage of each year's cases "
             "by calendar month, 2007-2024 (band +/-1 SD) and 2022-2024.", width_cm=12.5)
    r.h2("5.3 Spatial distribution (48-month surveillance window)")
    r.p(f"In the surveillance window ({c['dq']['window_start'][:7]} to {c['dq']['window_end'][:7]}), Western Province "
        f"accounted for {prov.loc['Western']:.1f}% of all cases. Colombo ({n0(es.loc['Colombo', 'total_cases'])}), "
        f"Gampaha ({n0(es.loc['Gampaha', 'total_cases'])}) and Kandy ({n0(es.loc['Kandy', 'total_cases'])}) had the most "
        "cases, while per head of population Jaffna was highest "
        f"({n0(es.loc['Jaffna', 'cum_incidence_per_100k'])} per 100,000 over 48 months), driven by a single "
        f"{n0(es.loc['Jaffna', 'max_monthly'])}-case month in January 2024 (Figure {r.fig_no + 1}). Districts therefore "
        "differ in both level and volatility, which motivates pooling them in one model with district-level features, "
        "and grouping them into risk tiers.")
    r.figure(c["ofigs"] / "03_district_heatmap.png", "District x month cases in the surveillance window "
             "(log scale), districts sorted by total cases.", width_cm=15)
    r.h2("5.4 District risk tiers (K-means)")
    k = c["kval"]
    best = k.loc[k.silhouette.idxmax()]
    cl = c["clusters"]
    tiers = cl.groupby("cluster").district.apply(lambda s: ", ".join(sorted(s)))
    r.p("Each district is described by five features computed over the surveillance window: mean monthly incidence "
        "per 100,000, volatility (coefficient of variation), peak-to-mean ratio, seasonal amplitude and normalised trend "
        "slope. After log-scaling and standardisation, K-means was run for k = 2 to 8 with 20 initialisations and seed "
        f"42. The silhouette score peaked at k = {int(best.k)} ({best.silhouette:.3f}; k = 2 gave "
        f"{k.set_index('k').loc[2, 'silhouette']:.3f}), and the elbow plot agrees that little is gained beyond k = 6. "
        f"Clusters are relabelled from lowest to highest mean incidence to give risk tiers (Table {r.tab_no + 1}).")
    prof = {0: "Low incidence, stable", 1: "Low average, sharp outbreaks (peaks about 10x the mean)",
            2: "Moderate incidence, strong seasonality", 3: "Moderate-to-high incidence, steady year-round",
            4: "High incidence, rising trend", 5: "Highest incidence, outbreak-driven"}
    rows = []
    for t in sorted(tiers.index):
        sub = cl[cl.cluster == t]
        rows.append([f"Tier {t + 1}", tiers[t], f"{sub.mean_incidence_100k.mean():.1f}", prof.get(t, "")])
    r.table(["Tier", "Districts", "Mean monthly incidence /100k", "Profile"], rows,
            "District risk tiers from K-means (k = 6, surveillance window).", col_widths_cm=[1.6, 7.6, 2.6, 4.6], font_pt=8.5)
    r.p("The tiers are descriptive: they summarise how dengue has behaved in each district and are shown on the "
        "dashboard, but they are not used as model inputs, which keeps the forecasting experiment independent of a "
        "clustering choice made on the whole window.")
    r.h2("5.5 Weather and dengue")
    r.p("To check whether weather carries information beyond seasonality, both log cases and each weather variable "
        "were adjusted by removing their district x calendar-month means, and the pooled correlation was computed with "
        f"weather k months earlier (Figure {r.fig_no + 1}). Rainfall correlates most strongly at a {int(rain.idxmax())}-month "
        f"lag (r = {rain.max():.2f}) and temperature at a {int(temp.idxmax())}-month lag (r = {temp.max():.2f}). These "
        "lags match the biology (rain creates breeding sites, mosquito populations and virus transmission build up over "
        "the following weeks), but the correlations are weak. Weather is therefore worth testing as a predictor, with a "
        "modest expected gain once recent case counts are already in the model.")
    r.figure(c["ofigs"] / "11_weather_lag_correlation.png", "Correlation between seasonally adjusted log cases and "
             "weather k months earlier, pooled over districts, 2007-2025.", width_cm=12.5)


# ---------------------------------------------------------------------------- 6 methods
def methods(r, c):
    s = c["summ"]
    g = s["gbm_params"]
    r.h1("6. Methods")
    r.h2("6.1 Problem formulation")
    r.p("Let y(d, t) be the number of cases in district d in month t. At a forecast origin t (the last month with data), "
        "the task is to predict y(d, t + h) for every district and for h = 1, 3, 6 and 12 months, using only "
        "information available at t. National forecasts are the sum of the 25 district forecasts for every model, so "
        "district and national results are consistent.")
    r.p("The machine-learning models use the **direct** multi-horizon strategy: one model per horizon, trained on "
        "pairs (features at origin s, cases at s + h). This avoids feeding a model's own errors back into itself, at "
        "the cost of training four models. The models are **global**: one model per horizon is trained on all 25 "
        "districts together, with district-level features, so small districts borrow strength from large ones.")
    r.h2("6.2 Models")
    r.table(["Model", "Description", "Role"], [
        ["Seasonal naive", "y(d, t+h) = y(d, t+h-12): the same calendar month one year earlier", "Baseline"],
        ["SARIMA", "Per district, SARIMA(1,0,1)(0,1,1)12 on log(1+cases), maximum likelihood, refit at every origin "
                   "(statsmodels)", "Statistical"],
        ["RF, 48-month window", "Milestone 2 Random Forest, trained only on the 48 months before the origin", "M2 reference"],
        ["RF, full history", "Same Random Forest and features, trained on all months from 2007", "ML"],
        ["GBM, full history", "Histogram gradient boosting (scikit-learn), same features, tuned on validation", "ML"],
        ["RF + weather, GBM + weather", "As above, plus seven lagged weather features", "Weather ablation"]],
        "Candidate models.", col_widths_cm=[3.6, 9.6, 3.0], font_pt=8.5)
    r.p("SARIMA's seasonal difference (D = 1) captures the yearly cycle, the AR(1) and MA(1) terms capture "
        "month-to-month persistence, and the seasonal MA(1) term smooths the seasonal pattern. The order was fixed in "
        "advance as a standard airline-type specification rather than searched per district, which keeps 25 x 83 refits "
        "affordable and avoids over-fitting order selection to a short validation period.")
    r.h2("6.3 Features")
    r.table(["Feature", "Definition (all on log(1+cases), using data up to the origin t)"], [
        ["lag0, lag1, lag2, lag5, lag11", "Cases at t, t-1, t-2, t-5, t-11"],
        ["roll3, roll6, roll12", "Mean over the last 3, 6 and 12 months"],
        ["seasonal_lag", "Cases in the target's calendar month one year before the target (t+h-12)"],
        ["district_level", "District's mean over all months up to t (identifies the district's scale)"],
        ["month_sin, month_cos", "Target calendar month on the unit circle"],
        ["rain_t, rain_t1, rain_t2", "log(1 + monthly rainfall) at t, t-1, t-2 (weather models only)"],
        ["rain_3m", "log(1 + rainfall total over t-2..t)"],
        ["temp_t, temp_t1, rh_t", "Mean temperature at t and t-1; mean relative humidity at t"]],
        "Features. Weather features use observed weather up to the origin only: future weather is never used, so the "
        "models could be run in practice without a weather forecast.", col_widths_cm=[4.8, 11.4], font_pt=8.5)
    r.h2("6.4 Hyper-parameters")
    r.p("The Random Forest keeps the Milestone 2 settings (200 trees, minimum 2 samples per leaf, 60% of features per "
        "split) so that the 48-month and full-history runs differ only in their training data. Gradient boosting was "
        "tuned on the validation split over a small grid of learning rate {0.03, 0.1} x maximum leaf nodes {15, 31} "
        "(300 iterations, minimum 20 samples per leaf, L2 = 1.0); the configuration with the lowest mean district MAE "
        f"was learning rate {g['learning_rate']} with {g['max_leaf_nodes']} leaf nodes (Section 8.1). "
        "All random elements use seed 42.")
    r.h2("6.5 Evaluation protocol")
    r.p("The evaluation is a rolling-origin, expanding-window back-test: at every origin each model is refit on data up "
        "to the origin and forecasts the next 1, 3, 6 and 12 months. Results are grouped by **target month** into two "
        f"chronological splits (Table {r.tab_no + 1}).")
    r.table(["Split", "Target months", "Purpose"], [
        ["Training", "From 2007-01 up to each origin (expanding)", "Model fitting at every origin"],
        ["Validation", f"{s['validation'][0][:7]} to {s['validation'][1][:7]} (36 months)",
         "GBM tuning, model selection, interval calibration"],
        ["Test", f"{s['test'][0][:7]} to {s['test'][1][:7]} (36 months)", "Reported once; no choice made on it"]],
        "Chronological splits.", col_widths_cm=[2.6, 6.4, 7.2])
    r.p("Model selection uses one pre-declared rule: the candidate with the lowest district-level MAE on the validation "
        "split, averaged over the four horizons. The selected model is then reported on the test split together with "
        "every other candidate, so the reader can see whether the validation choice held up.")
    r.h2("6.6 Metrics and tests")
    r.bullets([
        "**MAE** (cases per month) is the main metric: it is in natural units and robust to the many small districts. "
        "**RMSE** penalises large misses (outbreaks). **MAPE** is reported for completeness but excludes zero months and "
        "is unstable for small districts. **Skill** is the percentage MAE reduction against the seasonal-naive baseline.",
        "**Diebold-Mariano test.** For two models, the loss differential is the difference in absolute errors, summed "
        "over districts for each target month (so the 25 correlated district errors of a month count once). The test "
        "uses a Newey-West variance with h - 1 lags and the Harvey-Leybourne-Newbold correction, with a t distribution.",
        "**80% prediction intervals** are empirical: the 10th and 90th percentiles of validation-split log residuals of "
        "the selected model, per horizon and level, are added to the log forecast. Coverage is then measured on the "
        "test split, which fixes the Milestone 2 weakness of measuring coverage on the same data used to set it.",
        "**Error analysis**: per-district skill, errors in high-incidence months (top quarter of national months in the "
        "test split) versus other months, and permutation importance of the selected model's features."])


# ---------------------------------------------------------------------------- 7 system
def system(r, c):
    r.h1("7. System architecture and dashboard")
    r.p("The system is a four-layer pipeline (Figure {}): public data sources, an ETL layer with a file-based store, "
        "the analytics layer and the dashboard. Every step is a script that can be run on its own or through "
        "`run_all.bat` / `run_all.sh`; outputs are plain CSV and PNG files, so each layer can be inspected and "
        "replaced independently.".format(r.fig_no + 1))
    r.figure(c["figs"] / "architecture_m3.png", "System architecture (Milestone 3).", width_cm=16)
    r.table(["Layer", "Components", "Implementation"], [
        ["Sources", "Epidemiology Unit WER cases, Open-Meteo weather, boundaries, census population",
         "R export script, `fetch_weather.py` (cached, rate-limit aware)"],
        ["ETL and store", "Cleaning, aggregation, quality report; CSV store",
         "`preprocess.py`; `data/processed/*.csv`"],
        ["Analytics", "EDA, K-means risk tiers, forecasting experiment, final forecasts",
         "`eda.py`, `eda_longterm.py`, `clustering.py`, `forecast.py` (scikit-learn, statsmodels, joblib)"],
        ["Delivery", "Interactive dashboard", "`app.py` (Streamlit + Plotly)"]],
        "Implementation of each layer.", col_widths_cm=[2.6, 6.6, 7.0], font_pt=8.5)
    r.h2("7.1 Dashboard")
    r.p("The Streamlit dashboard has six tabs. **Risk map**: districts coloured by incidence or cases for any month in "
        "the surveillance window, with a district selector showing its cases, incidence and number of polling divisions. "
        "**Trends**: monthly series for the country or any district. **Clusters**: the six risk tiers on a map with "
        "their profile features. **Forecast**: observed series plus the 1/3/6/12-month forecasts of the selected model "
        "with 80% intervals. **Model evaluation** (new in Milestone 3): skill against the baseline by horizon, for the "
        "validation or test split and the district or national level, so users can see how far ahead the forecasts "
        "deserve trust. **2026 Forecast / Predictions** (new): the month-by-month outlook for January - December 2026 "
        "(Section 8.8). Users choose a district or the whole country, a month or the full-year view, and see the "
        "predicted cases with the 80% interval, a Low / Moderate / High risk level, and the difference from the "
        "2021-2025 average for the same calendar month. A risk map and a district hotspot ranking show every district "
        "for the chosen month (Figure {}).".format(r.fig_no + 3))
    r.figure(c["figs"] / "dashboard_riskmap.jpg", "Dashboard, risk-map tab (November 2025, Colombo selected, incidence "
             "per 100,000). Dots are the 160 polling divisions at indicative positions. Boundaries: geoBoundaries (CC BY 4.0).",
             width_cm=15)
    r.figure(c["figs"] / "dashboard_evaluation.jpg", "Dashboard, model-evaluation tab (test split, district level): skill "
             "against the seasonal-naive baseline by horizon, and MAE per model.", width_cm=15)
    r.figure(c["figs"] / "dashboard_2026.png", "Dashboard, 2026 Forecast / Predictions tab (Colombo, full-year view): "
             "predicted monthly cases with the 80% interval, markers coloured by risk level, against the 2021-2025 "
             "average for the same month; left, the predicted risk level of every district for January 2026.", width_cm=15)
    r.p("The 2026 tab also has a scenario panel for demonstrations. Its high and low scenarios are the model's own 80% "
        "interval bounds, and a what-if slider scales the predictions by a stated percentage (for example 200% for an "
        "epidemic year such as 2017), with a warning whenever a scenario is shown instead of the central forecast. "
        "Weather sliders were deliberately not added: the selected model does not use weather, and even the "
        "weather-informed models use only weather observed before the forecast origin, so changing future rainfall "
        "would not change any model's forecast, and the experiment found no significant gain from weather (Section 8.4). "
        "Because cases are published only by district, the 160 electoral (polling) divisions inherit their district's "
        "risk level; division-level forecasts would need division-level case data.")
    r.h2("7.2 Design decisions")
    r.bullets([
        "**Files instead of a database.** At 25 districts x 227 months the data fits in memory; CSV keeps the pipeline "
        "transparent and dependency-free. PostgreSQL/PostGIS and an API layer were planned but deferred (Section 10).",
        "**Batch, not streaming.** Reports are weekly and the models are monthly, so a scheduled monthly re-run is "
        "sufficient; the full experiment takes under an hour and producing a new forecast takes seconds.",
        "**Weather download is cached and optional.** The raw weather table is committed and reused, so the pipeline "
        "runs offline and does not depend on the API staying available."])


def write_all(r, c):
    title_page(r, c)
    abstract(r, c)
    contents(r, c)
    introduction(r, c)
    background(r, c)
    data(r, c)
    preprocessing(r, c)
    eda(r, c)
    methods(r, c)
    system(r, c)
    results(r, c)
    discussion(r, c)
    limitations(r, c)
    conclusion(r, c)
    future_work(r, c)
    references(r, c)
    appendix_reproducibility(r, c)
    appendix_config(r, c)
