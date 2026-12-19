"""Scenes of the Milestone 3 demonstration video: what is shown and what is said.
Single source for make_video.py (video) and demo_script.md (written script).

Frame kinds:
  ("card", heading, [bullet, ...])   text slide
  ("fig", path, heading)            report / EDA figure under a heading
  ("dash", path, label)             dashboard screenshot with a small label
Numbers quoted are from outputs/m3/ (test split = targets Dec 2022 - Nov 2025)."""

TITLE = "Forecasting Monthly Dengue Cases Dashboard in Sri Lanka's Districts"
REPO = "https://github.com/RathnayakaRMYR268485K/capstoneproject"
M2_VIDEO = "https://youtu.be/VRI8qsCrZmM"
REPORT = "docs/final_report/Final_Report_Dengue_Forecasting_Sri_Lanka.pdf"
F = "docs/final_report/figures/"
O = "outputs/figures/"
D = "docs/demo/frames/dash_"

SCENES = [
    dict(name="Introduction", rubric="Overview",
         frames=[("title", None, None)],
         say="This is the final demonstration of my CS5998 capstone project: Forecasting Monthly Dengue Cases "
             "Dashboard in Sri Lanka's Districts. The Milestone 2 demonstration, linked on screen, showed the first "
             "version of the pipeline and dashboard. This video shows what changed in Milestone 3, walks through the "
             "final dashboard, and summarises the evaluation in the final report."),

    dict(name="Problem and what changed", rubric="Problem execution and technical depth",
         frames=[("card", "The problem, and what Milestone 3 adds", [
             "Problem: forecast monthly suspected dengue cases for all 25 districts, 1, 3, 6 and 12 months ahead, "
             "with an honest measure of uncertainty",
             "Milestone 2 weakness: a Random Forest trained on 48 months could not beat the seasonal-naive "
             "baseline 12 months ahead",
             "Milestone 3: full 2007-2025 history (227 months, 799,456 cases)",
             "New models: SARIMA and gradient boosting, plus rainfall, temperature and humidity from ERA5",
             "New protocol: validation split for every choice, untouched test split, significance tests"])],
         say="The task is to forecast monthly suspected dengue cases for each of the twenty five districts, one, "
             "three, six and twelve months ahead, with an honest measure of uncertainty. In Milestone 2 the Random "
             "Forest, trained on only forty eight months, could not beat the simple seasonal-naive baseline twelve "
             "months ahead. Milestone 3 retrains everything on the full history from 2007 to 2025, adds SARIMA and "
             "gradient boosting, adds district weather, and replaces the single back-test with a validation split for "
             "every modelling choice and a separate test split that is reported once."),

    dict(name="End-to-end pipeline", rubric="End-to-end pipeline / system completeness",
         frames=[("fig", F + "architecture_m3.png", "End-to-end pipeline")],
         say="Here is the end-to-end system. Weekly district reports from the Epidemiology Unit, daily weather from the "
             "Open-Meteo archive of ERA5, district boundaries and census population go through one preprocessing "
             "step into a set of clean CSV tables. From those, the exploratory analysis, the K-means risk tiers and "
             "the forecasting experiment are run, and the Streamlit dashboard reads their outputs. Every step is a "
             "script, and one command runs the whole pipeline."),

    dict(name="Data preparation", rubric="Data preparation and engineering quality",
         frames=[("card", "Data preparation", [
             "25,766 weekly rows; names standardised; Kalmunai merged into Ampara (991 rows)",
             "Weeks assigned to months by their own mid-date - fixes 125 spurious 'missing' weeks in 2009",
             "Only complete months kept (Dec 2006 and Dec 2025 dropped); 0 imputed values",
             "Weather: 6,940 days x 25 districts, cached and re-downloadable",
             "Every check logged in outputs/data_quality_report.json"]),
             ("fig", O + "09_yearly_totals_full.png", "Nineteen years of dengue in Sri Lanka")],
         say="Data preparation was rebuilt for the full history. District names are standardised and Kalmunai is "
             "merged into Ampara. Each week is now assigned to a month by its own mid-date; the Milestone 2 method "
             "used a fixed seven-day grid, which created a hundred and twenty five false missing weeks in 2009. Only "
             "complete months are kept, nothing had to be imputed, and every check is written to a data-quality "
             "report. The yearly totals show why the long history matters: very different years, including the 2017 "
             "epidemic and the COVID-19 low of 2020 and 2021."),

    dict(name="Dashboard: risk map", rubric="End-to-end pipeline / system completeness",
         frames=[("dash", D + "01_riskmap.png", "Risk map - November 2025, Colombo"),
                 ("dash", D + "02_riskmap_jan2024_jaffna.png", "Risk map - January 2024, Jaffna"),
                 ("dash", D + "03_riskmap_cases.png", "Risk map - coloured by cases")],
         say="Now the dashboard itself. The risk map colours each district by incidence per hundred thousand people "
             "for the chosen month, with the selected district outlined and its cases, incidence and number of polling "
             "divisions on the right. Moving the slider back to January 2024, the peak of the last epidemic, and "
             "selecting Jaffna shows more than three thousand cases in a month. The map can also be coloured by raw "
             "case counts."),

    dict(name="Dashboard: trends and clusters", rubric="End-to-end pipeline / system completeness",
         frames=[("dash", D + "04_trends_national.png", "Trends - national"),
                 ("dash", D + "05_trends_colombo.png", "Trends - Colombo"),
                 ("dash", D + "06_clusters_map.png", "Risk tiers (K-means, k = 6)"),
                 ("dash", D + "07_clusters_table.png", "Risk-tier profiles")],
         say="The trends tab shows monthly cases nationally or for any district, here Colombo. The clusters tab shows "
             "the six risk tiers from K-means, chosen by the silhouette score, and the table below gives each "
             "district's profile: mean incidence, volatility, peak-to-mean ratio, seasonal amplitude and trend. "
             "Jaffna forms its own highest-incidence, most outbreak-driven tier."),

    dict(name="Dashboard: forecasts", rubric="End-to-end pipeline / system completeness",
         frames=[("dash", D + "08_forecast_national.png", "Forecast - national"),
                 ("dash", D + "09_forecast_colombo.png", "Forecast - Colombo"),
                 ("dash", D + "10_forecast_table.png", "Forecast table with 80% intervals")],
         say="The forecast tab shows the observed series and the forecasts for one, three, six and twelve months "
             "ahead from the selected model, SARIMA, with an eighty percent prediction interval. Nationally, the "
             "forecast for December 2025 is about four thousand two hundred cases. The intervals are wide on "
             "purpose: they were calibrated on out-of-sample errors, and they tell the user how far to trust each "
             "horizon."),

    dict(name="Dashboard: model evaluation", rubric="Baseline, improvements and comparative analysis",
         frames=[("dash", D + "11_eval_test_district.png", "Model evaluation - test split, district level"),
                 ("dash", D + "13_eval_validation_district.png", "Model evaluation - validation split"),
                 ("dash", D + "14_eval_test_national.png", "Model evaluation - test split, national level")],
         say="The new model evaluation tab compares every model with the seasonal-naive baseline, which forecasts the "
             "same month last year. Above zero means better than the baseline. On the test split, every model trained "
             "on the full history beats the baseline at every horizon; only the Milestone 2 configuration, in red, "
             "falls below it at twelve months. Switching to the validation split shows that SARIMA was best there, "
             "which is why it was selected."),

    dict(name="Dashboard: 2026 predictions", rubric="End-to-end pipeline / system completeness",
         frames=[("dash", D + "15_2026_national_top.png", "2026 Forecast / Predictions - national, January"),
                 ("dash", D + "16_2026_national_year.png", "2026 - national, full year"),
                 ("dash", D + "17_2026_colombo_year.png", "2026 - Colombo, full year"),
                 ("dash", D + "18_2026_july_ranking.png", "2026 - July hotspot ranking"),
                 ("dash", D + "19_2026_high_scenario.png", "2026 - high scenario")],
         say="The new 2026 Forecast and Predictions tab gives the month-by-month outlook for January to December 2026. "
             "For the selected district or the whole country and the selected month, it shows the predicted cases, a "
             "low, moderate or high risk level based on incidence per hundred thousand, and the difference from the "
             "2021 to 2025 average for the same month. The full-year view plots the 2026 predictions with their eighty "
             "percent interval against that average; here, Colombo is high risk in the first months of the year. The "
             "single-month view ranks every district as a hotspot, here for July 2026. A scenario panel shows the high "
             "or low end of the interval, or a stated what-if adjustment, with a clear warning. Weather sliders are not "
             "offered, because the model does not use future weather. Electoral divisions inherit their district's "
             "level, since cases are only published by district. Nationally, the model expects about thirty three "
             "thousand cases in 2026, below recent years, but it cannot foresee an epidemic."),

    dict(name="Evaluation protocol", rubric="Evaluation, analysis and interpretation",
         frames=[("card", "How the models were evaluated", [
             "Expanding-window back-test: every model refit at every forecast origin; no future data",
             "Validation (targets Dec 2019 - Nov 2022): GBM tuning, model selection, interval calibration",
             "Test (targets Dec 2022 - Nov 2025): reported once, no choices made on it",
             "Selection rule fixed in advance: lowest mean district MAE on validation -> SARIMA",
             "Diebold-Mariano tests for differences; error analysis by district, epidemic months, features"])],
         say="All results come from an expanding-window back-test, where each model is refitted at every forecast "
             "origin using only data available at that time. Gradient-boosting tuning, model selection and interval "
             "calibration all used the validation targets from December 2019 to November 2022. The test targets, "
             "December 2022 to November 2025, were used only to report results. Differences between models are "
             "checked with Diebold-Mariano tests."),

    dict(name="Main results", rubric="Baseline, improvements and comparative analysis",
         frames=[("fig", F + "skill_vs_horizon_test.png", "Skill against the seasonal-naive baseline (test split)"),
                 ("fig", F + "mae_by_model_split.png", "Validation versus test")],
         say="On the test split, SARIMA cut district-level error by forty six percent one month ahead, from a hundred "
             "and thirty three to seventy one cases per district per month, and the gain is highly significant. Skill "
             "falls with horizon to between fifteen and twenty seven percent at twelve months, and those longer-horizon "
             "gains are not statistically significant. Training on the full history was the clearest improvement: "
             "twelve-month error fell from a hundred and forty five to a hundred and six cases, and the difference is "
             "significant at every horizon. Note also that the ranking changed between splits. SARIMA was best on "
             "validation, but gradient boosting was significantly better than SARIMA at twelve months on test."),

    dict(name="Error analysis", rubric="Evaluation, analysis and interpretation",
         frames=[("fig", F + "backtest_national_test.png", "National forecasts on the test split"),
                 ("fig", F + "district_skill_test.png", "Skill by district"),
                 ("fig", F + "interval_coverage_test.png", "Coverage of the 80% intervals")],
         say="The national back-test shows why the baseline loses: it repeats last year's epidemic, while the models "
             "follow the current level. It also shows their main weakness: six months ahead, no model anticipated the "
             "2023 to 2024 peak, and in epidemic months all models under-forecast. One month ahead, SARIMA beat the "
             "baseline in all twenty five districts. The eighty percent intervals covered eighty eight to ninety one "
             "percent of district outcomes, but only fifty eight percent nationally at twelve months. Adding weather "
             "made no significant difference."),

    dict(name="Limitations and trade-offs", rubric="Reflection on limitations, trade-offs and professional judgment",
         frames=[("card", "Limitations and trade-offs", [
             "District level only: cases are not published for the 160 electoral divisions",
             "Suspected, notified cases; reporting and care-seeking changed (2007-08, COVID-19)",
             "36-month validation and test periods: limited test power; ranking changed between them",
             "No model foresees epidemic size - useful as a 1-month warning and seasonal outlook",
             "Trade-offs: depth over breadth (no LSTM); CSV + Streamlit over PostGIS + API; one model for all horizons",
             "A post-hoc SARIMA/RF/GBM average did best on test, but is reported as future work, not as the result"])],
         say="Section ten of the report reflects on the limitations. The analysis is at district level, because cases "
             "are not published for the hundred and sixty electoral divisions in the original proposal. The data are "
             "suspected, notified cases, and reporting changed over time. The validation and test periods are each "
             "only thirty six months, which limits the power of the tests. Most importantly, no model foresees the "
             "size of an epidemic, so the system should be used as a one-month early warning and a seasonal outlook. "
             "I also chose depth over breadth, and a simple file-based design over a database. Finally, an average of "
             "SARIMA and the two tree models did best on test, but because I defined it after seeing the test results, "
             "it is reported as future work rather than as the result."),

    dict(name="Reproducibility", rubric="Reproducibility and technical transparency",
         frames=[("card", "Reproducibility", [
             "pip install -r requirements.txt   (all versions pinned, Python 3.14)",
             "run_all.bat  or  sh run_all.sh   (whole pipeline, about 35 minutes on a laptop CPU)",
             "Random seed 42 everywhere; SARIMA deterministic; splits defined in src/config.py",
             "python docs/final_report/build_report.py rebuilds every number in the report",
             "Checklist: Appendix A of the report and docs/Reproducibility_Checklist.md",
             "Raw data committed; Git history records each step"])],
         say="Everything is reproducible. Package versions are pinned, one script runs the whole pipeline in about "
             "thirty five minutes on a laptop, the random seed is fixed, and the splits are defined in one config file. "
             "The final report is itself generated from the pipeline outputs, so every number in it can be rebuilt. "
             "The reproducibility checklist is in Appendix A of the report and in the repository."),

    dict(name="Future work", rubric="Reflection on limitations, trade-offs and professional judgment",
         frames=[("card", "Future work and future enhancements", [
             "Combine SARIMA and gradient boosting; confirm on months after November 2025",
             "Leading indicators of epidemics: serotype and entomological surveillance",
             "MOH-area or division-level data, so the 160 divisions get their own forecasts",
             "Mobile app (future phase): background geofencing checks the predicted risk of the area the user enters "
             "and sends a push alert in a High-risk hotspot",
             "Location checked on the device only, opt-in; not part of the current web dashboard"])],
         say="Section twelve of the report sets out future work: combining SARIMA and gradient boosting, adding leading "
             "indicators such as serotype surveillance, and obtaining data below district level. It also describes a "
             "planned enhancement: a mobile application powered by the same predictive engine. Using background "
             "geofencing, the app will check the predicted risk of the area a user enters and send a push notification "
             "when they enter a high-risk dengue hotspot. Location is checked on the phone and never uploaded. This "
             "feature is intentionally excluded from the current web dashboard and is scoped for future mobile "
             "development."),

    dict(name="Conclusion", rubric="Report quality, communication and professionalism",
         frames=[("end", None, None)],
         say="To conclude: one-month-ahead forecasts are about twice as accurate as the seasonal-naive rule, the full "
             "history is essential for longer horizons, weather adds little at this resolution, and no model predicts "
             "the size of an epidemic. The dashboard now adds a 2026 outlook with risk levels for every district. The "
             "code, the final report and the Milestone 2 demonstration are linked on screen. Thank you for watching."),
]
