"""Step 5 - forecasting experiment (Milestone 3).

Question: how far ahead can monthly district dengue cases be forecast better than the seasonal-naive
baseline, and do (a) a longer training history, (b) a different learner and (c) lagged weather help?

Models (all forecast every district for horizons h = 1, 3, 6, 12 months)
  seasonal_naive   same calendar month last year (baseline)
  sarima           per-district SARIMA(1,0,1)(0,1,1)12 on log1p(cases), refit at every origin
  rf_48m           Milestone 2 Random Forest, trained only on the 48 months before the origin
  rf_full          same Random Forest and features, trained on the full history from 2007
  gbm_full         histogram gradient boosting, same features, full history (tuned on validation)
  rf_weather       rf_full  + lagged rainfall / temperature / humidity features
  gbm_weather      gbm_full + lagged weather features

Protocol: rolling-origin (expanding-window) back-test, model refit at every origin, features use only
data observed at the origin (weather is lagged too: future weather is never used). Splits are by target
month: validation 2019-12..2022-11 (selection, tuning, interval calibration), test 2022-12..2025-11
(reported once). National forecasts are the sum of the district forecasts for every model.
"""
import json
import sys
import time
import warnings

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from joblib import Parallel, delayed
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance

from config import *

M3 = OUT / "m3"
M3.mkdir(exist_ok=True)
MIN_T = 11                 # first origin with 12 months of history (lag-11 feature)
WINDOW_48 = 48             # Milestone 2 training window
BASE_FEATURES = ["lag0", "lag1", "lag2", "lag5", "lag11", "roll3", "roll6", "roll12",
                 "seasonal_lag", "district_level", "month_sin", "month_cos"]
WEATHER_FEATURES = ["rain_t", "rain_t1", "rain_t2", "rain_3m", "temp_t", "temp_t1", "rh_t"]
RF_PARAMS = dict(n_estimators=200, min_samples_leaf=2, max_features=0.6)       # carried over from M2
GBM_GRID = [dict(learning_rate=lr, max_leaf_nodes=nl, max_iter=300, min_samples_leaf=20, l2_regularization=1.0)
            for lr in (0.03, 0.1) for nl in (15, 31)]
ML_MODELS = ["rf_48m", "rf_full", "gbm_full", "rf_weather", "gbm_weather"]
ALL_MODELS = ["seasonal_naive", "sarima"] + ML_MODELS


# ----------------------------------------------------------------------------- data
def load():
    d = pd.read_csv(PROC / "monthly_district_full.csv", parse_dates=["month"])
    Y = d.pivot(index="month", columns="district", values="cases").astype(float)
    wfile = PROC / "weather_monthly_district.csv"
    W = None
    if wfile.exists():
        w = pd.read_csv(wfile, parse_dates=["month"])
        W = {v: w.pivot(index="month", columns="district", values=v).reindex(index=Y.index, columns=Y.columns).values
             for v in ("rain_mm", "temp_c", "rh_pct")}
        if any(np.isnan(a).any() for a in W.values()):
            raise ValueError("weather data does not cover every district-month of the case data")
    return Y, W


def features(L, months, t, h, W=None):
    """Feature matrix (districts x features) for origin t and target t+h, using data <= t only."""
    tm = (months[t].month + h - 1) % 12 + 1
    D = L.shape[1]
    f = [L[t], L[t - 1], L[t - 2], L[t - 5], L[t - 11],
         L[t - 2:t + 1].mean(0), L[t - 5:t + 1].mean(0), L[t - 11:t + 1].mean(0),
         L[t + h - 12],                                          # same calendar month as the target, last year
         L[:t + 1].mean(0),                                      # district's long-run level up to t
         np.full(D, np.sin(2 * np.pi * tm / 12)), np.full(D, np.cos(2 * np.pi * tm / 12))]
    if W is not None:
        r = np.log1p(W["rain_mm"])
        f += [r[t], r[t - 1], r[t - 2], np.log1p(W["rain_mm"][t - 2:t + 1].sum(0)),
              W["temp_c"][t], W["temp_c"][t - 1], W["rh_pct"][t]]
    return np.column_stack(f)


def training_set(L, months, h, t, W=None, window=None):
    """All (origin s, target s+h) pairs whose target is observed by origin t."""
    s_min = MIN_T if window is None else max(MIN_T, t - window + 1 + MIN_T)
    S = range(s_min, t - h + 1)
    X = np.vstack([features(L, months, s, h, W) for s in S])
    y = np.concatenate([L[s + h] for s in S])
    return X, y


def make_model(kind, gbm_params):
    if kind.startswith("rf"):
        return RandomForestRegressor(**RF_PARAMS, random_state=RANDOM_STATE, n_jobs=-1)
    return HistGradientBoostingRegressor(**gbm_params, random_state=RANDOM_STATE)


def ml_predict(kind, L, months, h, t, W, gbm_params):
    use_w = W if kind.endswith("weather") else None
    X, y = training_set(L, months, h, t, use_w, WINDOW_48 if kind == "rf_48m" else None)
    m = make_model(kind, gbm_params).fit(X, y)
    return np.expm1(m.predict(features(L, months, t, h, use_w))).clip(min=0)


# ----------------------------------------------------------------------------- SARIMA
def sarima_path(series_log, steps=12):
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            fit = SARIMAX(series_log, order=(1, 0, 1), seasonal_order=(0, 1, 1, 12),
                          enforce_stationarity=False, enforce_invertibility=False).fit(disp=False, maxiter=200)
            return np.expm1(fit.forecast(steps)).clip(min=0)
        except Exception:
            return np.full(steps, np.nan)


def sarima_all(L, origins):
    """{origin: (12 x D) forecast paths}; one fit per district per origin, run in parallel."""
    jobs = [(t, j) for t in origins for j in range(L.shape[1])]
    res = Parallel(n_jobs=-1)(delayed(sarima_path)(L[:t + 1, j]) for t, j in jobs)
    out = {t: np.zeros((12, L.shape[1])) for t in origins}
    for (t, j), p in zip(jobs, res):
        out[t][:, j] = p
    return out


# ----------------------------------------------------------------------------- back-test
def target_origins(months, h, start, end):
    idx = np.where((months >= pd.Timestamp(start)) & (months <= pd.Timestamp(end)))[0]
    return [i - h for i in idx if i - h >= MIN_T]


def run_backtest(Y, W, models, start, end, gbm_params, sarima_cache=None):
    months, Yv = Y.index, Y.values
    L = np.log1p(Yv)
    rows = []
    for h in HORIZONS:
        for t in target_origins(months, h, start, end):
            preds = {}
            if "seasonal_naive" in models:
                preds["seasonal_naive"] = Yv[t + h - 12]
            if "sarima" in models:
                preds["sarima"] = sarima_cache[t][h - 1]
            for k in models:
                if k in ML_MODELS:
                    preds[k] = ml_predict(k, L, months, h, t, W, gbm_params)
            for j, dist in enumerate(Y.columns):
                rows.append(dict(origin=months[t], target=months[t + h], horizon=h, district=dist,
                                 actual=Yv[t + h, j], **{k: v[j] for k, v in preds.items()}))
        print(f"    h={h:2d} done", flush=True)
    bt = pd.DataFrame(rows)
    nat = bt.groupby(["origin", "target", "horizon"], as_index=False)[["actual"] + list(models)].sum(min_count=1)
    nat["district"] = "NATIONAL"
    return pd.concat([bt, nat], ignore_index=True)


# ----------------------------------------------------------------------------- evaluation
def metrics(a, p):
    a, p = np.asarray(a, float), np.asarray(p, float)
    ok = ~np.isnan(p)
    a, p = a[ok], p[ok]
    nz = a > 0
    return {"MAE": float(np.mean(np.abs(a - p))), "RMSE": float(np.sqrt(np.mean((a - p) ** 2))),
            "MAPE": float(np.mean(np.abs(a[nz] - p[nz]) / a[nz]) * 100),
            "MAE_log": float(np.mean(np.abs(np.log1p(a) - np.log1p(p)))), "n": int(a.size)}


def level(bt, lv):
    return bt[bt.district == "NATIONAL"] if lv == "national" else bt[bt.district != "NATIONAL"]


def evaluate(bt, models, split):
    out = []
    for h in HORIZONS:
        for lv in ("district", "national"):
            sub = level(bt[bt.horizon == h], lv)
            base = metrics(sub.actual, sub.seasonal_naive)["MAE"]
            for m in models:
                r = metrics(sub.actual, sub[m])
                out.append(dict(split=split, level=lv, horizon=h, model=m, **r,
                                skill_vs_naive_pct=(1 - r["MAE"] / base) * 100))
    return pd.DataFrame(out)


def diebold_mariano(bt, m1, m2, h, lv):
    """DM test on absolute errors; for the district level the loss differential is summed over districts
    per target month (handles cross-sectional correlation). HAC variance with h-1 lags, HLN correction."""
    sub = level(bt[bt.horizon == h], lv)
    d = (np.abs(sub.actual - sub[m1]) - np.abs(sub.actual - sub[m2])).groupby(sub.target).sum().values
    n = len(d)
    dbar = d.mean()
    gamma = [np.mean((d[k:] - dbar) * (d[:n - k] - dbar)) for k in range(h)]
    var = (gamma[0] + 2 * sum(gamma[1:])) / n
    if var <= 0:
        var = gamma[0] / n
    dm = dbar / np.sqrt(var)
    hln = np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    stat = dm * hln
    p = 2 * stats.t.sf(abs(stat), df=n - 1)
    return dict(model=m1, versus=m2, horizon=h, level=lv, n_months=n, mean_loss_diff=dbar, dm_stat=stat, p_value=p)


def interval_factors(bt, model, alpha=0.2):
    f = {}
    for h in HORIZONS:
        for lv in ("district", "national"):
            sub = level(bt[bt.horizon == h], lv)
            r = np.log1p(sub.actual) - np.log1p(sub[model])
            f[(h, lv)] = (float(np.quantile(r, alpha / 2)), float(np.quantile(r, 1 - alpha / 2)))
    return f


def coverage(bt, model, f):
    out = []
    for (h, lv), (lo, hi) in f.items():
        sub = level(bt[bt.horizon == h], lv)
        lo_v = np.expm1(np.log1p(sub[model]) + lo)
        hi_v = np.expm1(np.log1p(sub[model]) + hi)
        out.append(dict(horizon=h, level=lv, coverage_80pct=float(((sub.actual >= lo_v) & (sub.actual <= hi_v)).mean()),
                        mean_width=float((hi_v - lo_v).mean())))
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------- main
# Post-hoc check (declared as such in the report, NOT a selection candidate): equal-weight mean of the
# three strongest model families. It needs no refitting - it averages saved back-test predictions.
POSTHOC = {"ensemble_mean": ["sarima", "rf_full", "gbm_full"]}


def experiment(Y, W, models):
    """Tuning + SARIMA + validation/test back-tests. Slow (~30 min). Saves everything to outputs/m3/."""
    months, L = Y.index, np.log1p(Y.values)
    # 1) tune gradient boosting on the validation split (mean district MAE over the four horizons)
    print("Tuning GBM on validation ...")
    tune = []
    for i, p in enumerate(GBM_GRID):
        bt = run_backtest(Y, None, ["seasonal_naive", "gbm_full"], VAL_START, VAL_END, p)
        r = evaluate(bt, ["gbm_full"], "validation")
        r = r[r.level == "district"]
        tune.append(dict(config=i, **p, val_MAE=r.MAE.mean(), val_MAE_log=r.MAE_log.mean()))
    tune = pd.DataFrame(tune)
    tune.to_csv(M3 / "gbm_tuning_validation.csv", index=False)
    print(tune.round(3).to_string(index=False), flush=True)
    best = GBM_GRID[int(tune.val_MAE.idxmin())]

    # 2) SARIMA forecasts for every origin needed by both splits
    print("Fitting SARIMA ...", flush=True)
    origins = sorted({t for h in HORIZONS for s, e in ((VAL_START, VAL_END), (TEST_START, TEST_END))
                      for t in target_origins(months, h, s, e)})
    sar = sarima_all(L, origins)

    # 3) validation and test back-tests for all models
    for split, (s, e) in {"validation": (VAL_START, VAL_END), "test": (TEST_START, TEST_END)}.items():
        print(f"Back-test: {split}", flush=True)
        run_backtest(Y, W, models, s, e, best, sar).to_csv(M3 / f"backtest_{split}.csv", index=False)


def analyse(Y, W, models, t0):
    """Selection, tests, intervals, error analysis, importance, final forecasts - from the saved back-tests."""
    months, L = Y.index, np.log1p(Y.values)
    tune = pd.read_csv(M3 / "gbm_tuning_validation.csv")
    best = GBM_GRID[int(tune.val_MAE.idxmin())]
    res = {k: pd.read_csv(M3 / f"backtest_{k}.csv", parse_dates=["origin", "target"]) for k in ("validation", "test")}
    for k in res:
        for name, members in POSTHOC.items():
            res[k][name] = res[k][members].mean(axis=1)
    met = pd.concat([evaluate(res[k], models + list(POSTHOC), k) for k in res], ignore_index=True)
    met["posthoc"] = met.model.isin(list(POSTHOC))
    met.to_csv(M3 / "metrics.csv", index=False)

    # 4) model selection on validation (pre-declared rule): lowest mean district MAE across horizons,
    #    among the pre-declared candidates only
    val = met[(met.split == "validation") & (met.level == "district") & ~met.posthoc].groupby("model").MAE.mean()
    selected = val.drop("seasonal_naive").idxmin()
    ml_val = val[[m for m in ML_MODELS if m in val.index]]
    best_ml = ml_val.idxmin()
    print(f"Selected on validation: {selected}; best ML candidate on validation: {best_ml}")

    # 5) significance on test (Diebold-Mariano)
    pairs = [(selected, "seasonal_naive"), ("gbm_full", "seasonal_naive"), ("gbm_full", "sarima"),
             ("rf_full", "rf_48m"), ("ensemble_mean", "sarima")]
    if W is not None:
        pairs += [("rf_weather", "rf_full"), ("gbm_weather", "gbm_full")]
    pairs = list(dict.fromkeys((a, b) for a, b in pairs if a != b))
    dm = pd.DataFrame([diebold_mariano(res["test"], a, b, h, lv) for a, b in pairs
                       for h in HORIZONS for lv in ("district", "national")])
    dm.to_csv(M3 / "dm_tests.csv", index=False)

    # 6) intervals: calibrate on validation residuals, check coverage on test
    f_val = interval_factors(res["validation"], selected)
    cov = coverage(res["test"], selected, f_val)
    cov.to_csv(M3 / "interval_coverage_test.csv", index=False)

    # 7) error analysis on test: per-district skill, high-incidence vs other months
    te = level(res["test"], "district")
    dsk = []
    for (dist, h), g in te.groupby(["district", "horizon"]):
        a = metrics(g.actual, g[selected])["MAE"]; b = metrics(g.actual, g.seasonal_naive)["MAE"]
        dsk.append(dict(district=dist, horizon=h, MAE_selected=a, MAE_naive=b, skill_pct=(1 - a / b) * 100,
                        mean_cases=g.actual.mean()))
    pd.DataFrame(dsk).to_csv(M3 / "district_skill_test.csv", index=False)
    nat_act = level(res["test"], "national").groupby("target").actual.first()
    thr = nat_act.quantile(0.75)
    regime = []
    for h in HORIZONS:
        g = te[te.horizon == h].copy()
        g["high"] = g.target.map(nat_act) >= thr
        for hi, gg in g.groupby("high"):
            for m in dict.fromkeys([selected, "sarima", "gbm_full", "seasonal_naive"]):
                regime.append(dict(horizon=h, regime="high-incidence months" if hi else "other months",
                                   model=m, MAE=metrics(gg.actual, gg[m])["MAE"],
                                   bias=float((gg[m] - gg.actual).mean()), n_months=int(gg.target.nunique())))
    pd.DataFrame(regime).to_csv(M3 / "regime_errors_test.csv", index=False)

    # 8) permutation importance of the best ML candidate on validation (SARIMA has no feature inputs):
    #    trained on targets before the validation split, scored on validation rows
    use_w = W if best_ml.endswith("weather") else None
    names = BASE_FEATURES + (WEATHER_FEATURES if use_w is not None else [])
    imp = []
    v0 = int(np.where(months == pd.Timestamp(VAL_START))[0][0])
    for h in (1, 6):
        X, y = training_set(L, months, h, v0 - 1, use_w, WINDOW_48 if best_ml == "rf_48m" else None)
        mdl = make_model(best_ml, best).fit(X, y)
        org = target_origins(months, h, VAL_START, VAL_END)
        Xv = np.vstack([features(L, months, t, h, use_w) for t in org])
        yv = np.concatenate([L[t + h] for t in org])
        pi = permutation_importance(mdl, Xv, yv, n_repeats=10, random_state=RANDOM_STATE,
                                    scoring="neg_mean_absolute_error")
        imp += [dict(model=best_ml, horizon=h, feature=n, importance=m, std=s)
                for n, m, s in zip(names, pi.importances_mean, pi.importances_std)]
    pd.DataFrame(imp).to_csv(M3 / "feature_importance.csv", index=False)

    # 9) final forecasts from the last month; intervals calibrated on validation + test residuals
    f_all = interval_factors(pd.concat([res["validation"], res["test"]]), selected)
    t = len(months) - 1
    paths = sarima_all(L, [t])[t] if selected == "sarima" else None
    fc = []
    for h in HORIZONS:
        p = paths[h - 1] if paths is not None else ml_predict(selected, L, months, h, t, W, best)
        target = months[t] + pd.DateOffset(months=h)
        for j, dist in enumerate(list(Y.columns) + ["NATIONAL"]):
            v = p[j] if dist != "NATIONAL" else p.sum()
            lo, hi = f_all[(h, "national" if dist == "NATIONAL" else "district")]
            fc.append(dict(district=dist, horizon=h, target_month=target, forecast=v, model=selected,
                           lower80=max(0.0, np.expm1(np.log1p(v) + lo)), upper80=np.expm1(np.log1p(v) + hi)))
    pd.DataFrame(fc).to_csv(OUT / "forecasts.csv", index=False)

    # dashboard summary table (test split, MAE)
    piv = met[(met.split == "test") & ~met.posthoc].pivot_table(index=["level", "horizon"], columns="model", values="MAE")
    piv[f"{selected}_vs_naive_MAE_reduction_pct"] = (1 - piv[selected] / piv["seasonal_naive"]) * 100
    piv.round(2).to_csv(OUT / "model_comparison_MAE.csv")
    summ_path = M3 / "run_summary.json"
    prev = json.load(open(summ_path)) if summ_path.exists() else {}
    runtime = round((time.time() - t0) / 60, 1) if t0 else prev.get("experiment_runtime_minutes")
    json.dump(dict(selected_model=selected, best_ml_on_validation=best_ml, gbm_params=best, rf_params=RF_PARAMS,
                   models=models, posthoc=POSTHOC, validation=[VAL_START, VAL_END], test=[TEST_START, TEST_END],
                   experiment_runtime_minutes=runtime),
              open(summ_path, "w"), indent=2)
    print(met[met.level == "district"].pivot_table(index=["split", "horizon"], columns="model", values="MAE").round(1).to_string())
    print(dm.round(3).to_string(index=False))
    print(cov.round(3).to_string(index=False))


def run():
    """python forecast.py              full experiment + analysis (~30 min)
       python forecast.py --analyse    analysis only, from the saved back-tests in outputs/m3/ (seconds)"""
    t0 = time.time()
    Y, W = load()
    models = ALL_MODELS if W is not None else [m for m in ALL_MODELS if "weather" not in m]
    print(f"Data {Y.index[0]:%Y-%m}..{Y.index[-1]:%Y-%m}, {Y.shape[1]} districts, weather={'yes' if W is not None else 'no'}")
    if "--analyse" in sys.argv:
        analyse(Y, W, models, None)
    else:
        experiment(Y, W, models)
        analyse(Y, W, models, t0)
    print(f"Done in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    run()
