# Demonstration video script - Forecasting Monthly Dengue Cases Dashboard in Sri Lanka's Districts

Milestone 3 final demonstration. The video `Milestone3_Demo.mp4` is generated from `scenes.py` by `make_video.py`; the narration below is what is said in each scene. To record in your own voice, run `python docs/demo/record_voice.py` (it shows each scene, records it and rebuilds the video), or save each scene as `build/audio/NN.wav` and run `python docs/demo/make_video.py --keep-audio`.

* Code and system: https://github.com/RathnayakaRMYR268485K/capstoneproject
* Final report: `docs/final_report/Final_Report_Dengue_Forecasting_Sri_Lanka.pdf`
* Final demonstration video (YouTube): https://youtu.be/6q6WhrmIYFo
* Milestone 2 demo video: https://youtu.be/VRI8qsCrZmM

## 1. Introduction  (0:00)

*Rubric criterion:* Overview

*On screen:* Title slide with links

> This is the final demonstration of my CS5998 capstone project: Forecasting Monthly Dengue Cases Dashboard in Sri Lanka's Districts. The Milestone 2 demonstration, linked on screen, showed the first version of the pipeline and dashboard. This video shows what changed in Milestone 3, walks through the final dashboard, and summarises the evaluation in the final report.

## 2. Problem and what changed  (0:25)

*Rubric criterion:* Problem execution and technical depth

*On screen:* Slide: The problem, and what Milestone 3 adds

> The task is to forecast monthly suspected dengue cases for each of the twenty five districts, one, three, six and twelve months ahead, with an honest measure of uncertainty. In Milestone 2 the Random Forest, trained on only forty eight months, could not beat the simple seasonal-naive baseline twelve months ahead. Milestone 3 retrains everything on the full history from 2007 to 2025, adds SARIMA and gradient boosting, adds district weather, and replaces the single back-test with a validation split for every modelling choice and a separate test split that is reported once.

## 3. End-to-end pipeline  (1:06)

*Rubric criterion:* End-to-end pipeline / system completeness

*On screen:* Figure: End-to-end pipeline (`docs/final_report/figures/architecture_m3.png`)

> Here is the end-to-end system. Weekly district reports from the Epidemiology Unit, daily weather from the Open-Meteo archive of ERA5, district boundaries and census population go through one preprocessing step into a set of clean CSV tables. From those, the exploratory analysis, the K-means risk tiers and the forecasting experiment are run, and the Streamlit dashboard reads their outputs. Every step is a script, and one command runs the whole pipeline.

## 4. Data preparation  (1:44)

*Rubric criterion:* Data preparation and engineering quality

*On screen:* Slide: Data preparation; Figure: Nineteen years of dengue in Sri Lanka (`outputs/figures/09_yearly_totals_full.png`)

> Data preparation was rebuilt for the full history. District names are standardised and Kalmunai is merged into Ampara. Each week is now assigned to a month by its own mid-date; the Milestone 2 method used a fixed seven-day grid, which created a hundred and twenty five false missing weeks in 2009. Only complete months are kept, nothing had to be imputed, and every check is written to a data-quality report. The yearly totals show why the long history matters: very different years, including the 2017 epidemic and the COVID-19 low of 2020 and 2021.

## 5. Dashboard: risk map  (2:30)

*Rubric criterion:* End-to-end pipeline / system completeness

*On screen:* Dashboard: Risk map - November 2025, Colombo; Dashboard: Risk map - January 2024, Jaffna; Dashboard: Risk map - coloured by cases

> Now the dashboard itself. The risk map colours each district by incidence per hundred thousand people for the chosen month, with the selected district outlined and its cases, incidence and number of polling divisions on the right. Moving the slider back to January 2024, the peak of the last epidemic, and selecting Jaffna shows more than three thousand cases in a month. The map can also be coloured by raw case counts.

## 6. Dashboard: trends and clusters  (3:04)

*Rubric criterion:* End-to-end pipeline / system completeness

*On screen:* Dashboard: Trends - national; Dashboard: Trends - Colombo; Dashboard: Risk tiers (K-means, k = 6); Dashboard: Risk-tier profiles

> The trends tab shows monthly cases nationally or for any district, here Colombo. The clusters tab shows the six risk tiers from K-means, chosen by the silhouette score, and the table below gives each district's profile: mean incidence, volatility, peak-to-mean ratio, seasonal amplitude and trend. Jaffna forms its own highest-incidence, most outbreak-driven tier.

## 7. Dashboard: forecasts  (3:33)

*Rubric criterion:* End-to-end pipeline / system completeness

*On screen:* Dashboard: Forecast - national; Dashboard: Forecast - Colombo; Dashboard: Forecast table with 80% intervals

> The forecast tab shows the observed series and the forecasts for one, three, six and twelve months ahead from the selected model, SARIMA, with an eighty percent prediction interval. Nationally, the forecast for December 2025 is about four thousand two hundred cases. The intervals are wide on purpose: they were calibrated on out-of-sample errors, and they tell the user how far to trust each horizon.

## 8. Dashboard: model evaluation  (4:04)

*Rubric criterion:* Baseline, improvements and comparative analysis

*On screen:* Dashboard: Model evaluation - test split, district level; Dashboard: Model evaluation - validation split; Dashboard: Model evaluation - test split, national level

> The new model evaluation tab compares every model with the seasonal-naive baseline, which forecasts the same month last year. Above zero means better than the baseline. On the test split, every model trained on the full history beats the baseline at every horizon; only the Milestone 2 configuration, in red, falls below it at twelve months. Switching to the validation split shows that SARIMA was best there, which is why it was selected.

## 9. Dashboard: 2026 predictions  (4:35)

*Rubric criterion:* End-to-end pipeline / system completeness

*On screen:* Dashboard: 2026 Forecast / Predictions - national, January; Dashboard: 2026 - national, full year; Dashboard: 2026 - Colombo, full year; Dashboard: 2026 - July hotspot ranking; Dashboard: 2026 - high scenario

> The new 2026 Forecast and Predictions tab gives the month-by-month outlook for January to December 2026. For the selected district or the whole country and the selected month, it shows the predicted cases, a low, moderate or high risk level based on incidence per hundred thousand, and the difference from the 2021 to 2025 average for the same month. The full-year view plots the 2026 predictions with their eighty percent interval against that average; here, Colombo is high risk in the first months of the year. The single-month view ranks every district as a hotspot, here for July 2026. A scenario panel shows the high or low end of the interval, or a stated what-if adjustment, with a clear warning. Weather sliders are not offered, because the model does not use future weather. Electoral divisions inherit their district's level, since cases are only published by district. Nationally, the model expects about thirty three thousand cases in 2026, below recent years, but it cannot foresee an epidemic.

## 10. Evaluation protocol  (6:02)

*Rubric criterion:* Evaluation, analysis and interpretation

*On screen:* Slide: How the models were evaluated

> All results come from an expanding-window back-test, where each model is refitted at every forecast origin using only data available at that time. Gradient-boosting tuning, model selection and interval calibration all used the validation targets from December 2019 to November 2022. The test targets, December 2022 to November 2025, were used only to report results. Differences between models are checked with Diebold-Mariano tests.

## 11. Main results  (6:39)

*Rubric criterion:* Baseline, improvements and comparative analysis

*On screen:* Figure: Skill against the seasonal-naive baseline (test split) (`docs/final_report/figures/skill_vs_horizon_test.png`); Figure: Validation versus test (`docs/final_report/figures/mae_by_model_split.png`)

> On the test split, SARIMA cut district-level error by forty six percent one month ahead, from a hundred and thirty three to seventy one cases per district per month, and the gain is highly significant. Skill falls with horizon to between fifteen and twenty seven percent at twelve months, and those longer-horizon gains are not statistically significant. Training on the full history was the clearest improvement: twelve-month error fell from a hundred and forty five to a hundred and six cases, and the difference is significant at every horizon. Note also that the ranking changed between splits. SARIMA was best on validation, but gradient boosting was significantly better than SARIMA at twelve months on test.

## 12. Error analysis  (7:37)

*Rubric criterion:* Evaluation, analysis and interpretation

*On screen:* Figure: National forecasts on the test split (`docs/final_report/figures/backtest_national_test.png`); Figure: Skill by district (`docs/final_report/figures/district_skill_test.png`); Figure: Coverage of the 80% intervals (`docs/final_report/figures/interval_coverage_test.png`)

> The national back-test shows why the baseline loses: it repeats last year's epidemic, while the models follow the current level. It also shows their main weakness: six months ahead, no model anticipated the 2023 to 2024 peak, and in epidemic months all models under-forecast. One month ahead, SARIMA beat the baseline in all twenty five districts. The eighty percent intervals covered eighty eight to ninety one percent of district outcomes, but only fifty eight percent nationally at twelve months. Adding weather made no significant difference.

## 13. Limitations and trade-offs  (8:28)

*Rubric criterion:* Reflection on limitations, trade-offs and professional judgment

*On screen:* Slide: Limitations and trade-offs

> Section ten of the report reflects on the limitations. The analysis is at district level, because cases are not published for the hundred and sixty electoral divisions in the original proposal. The data are suspected, notified cases, and reporting changed over time. The validation and test periods are each only thirty six months, which limits the power of the tests. Most importantly, no model foresees the size of an epidemic, so the system should be used as a one-month early warning and a seasonal outlook. I also chose depth over breadth, and a simple file-based design over a database. Finally, an average of SARIMA and the two tree models did best on test, but because I defined it after seeing the test results, it is reported as future work rather than as the result.

## 14. Reproducibility  (9:41)

*Rubric criterion:* Reproducibility and technical transparency

*On screen:* Slide: Reproducibility

> Everything is reproducible. Package versions are pinned, one script runs the whole pipeline in about thirty five minutes on a laptop, the random seed is fixed, and the splits are defined in one config file. The final report is itself generated from the pipeline outputs, so every number in it can be rebuilt. The reproducibility checklist is in Appendix A of the report and in the repository.

## 15. Future work  (10:11)

*Rubric criterion:* Reflection on limitations, trade-offs and professional judgment

*On screen:* Slide: Future work and future enhancements

> Section twelve of the report sets out future work: combining SARIMA and gradient boosting, adding leading indicators such as serotype surveillance, and obtaining data below district level. It also describes a planned enhancement: a mobile application powered by the same predictive engine. Using background geofencing, the app will check the predicted risk of the area a user enters and send a push notification when they enter a high-risk dengue hotspot. Location is checked on the phone and never uploaded. This feature is intentionally excluded from the current web dashboard and is scoped for future mobile development.

## 16. Conclusion  (11:04)

*Rubric criterion:* Report quality, communication and professionalism

*On screen:* Closing slide with links

> To conclude: one-month-ahead forecasts are about twice as accurate as the seasonal-naive rule, the full history is essential for longer horizons, weather adds little at this resolution, and no model predicts the size of an epidemic. The dashboard now adds a 2026 outlook with risk levels for every district. The code, the final report and the Milestone 2 demonstration are linked on screen. Thank you for watching.

Total length: about 11 min 37 s.
