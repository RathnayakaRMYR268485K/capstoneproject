"""Dengue surveillance dashboard (Streamlit). Run:  streamlit run app.py
Reads the files produced by the pipeline (data/processed, outputs/). Not a substitute for official surveillance."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))
import pandas as pd, plotly.express as px, streamlit as st
from config import PROC, OUT, GEO, DISTRICTS

st.set_page_config(page_title="Dengue Forecasting Dashboard - Sri Lanka", layout="wide")

@st.cache_data
def load():
    d = pd.read_csv(PROC / "monthly_district.csv", parse_dates=["month"])
    cl = pd.read_csv(OUT / "district_clusters.csv").set_index("district")
    fc = pd.read_csv(OUT / "forecasts.csv", parse_dates=["target_month"])
    mt = pd.read_csv(OUT / "model_comparison_MAE.csv")
    m3 = OUT / "m3" / "metrics.csv"
    met = pd.read_csv(m3) if m3.exists() else None
    summ = OUT / "m3" / "run_summary.json"
    info = json.loads(summ.read_text()) if summ.exists() else {}
    return d, cl, fc, mt, met, info
d, cl, fc, mt, met, info = load()
MODEL_NAMES = {"seasonal_naive": "Seasonal naive (baseline)", "sarima": "SARIMA", "rf_48m": "Random Forest, 48-month window (M2)",
               "rf_full": "Random Forest, full history", "gbm_full": "Gradient boosting, full history",
               "rf_weather": "Random Forest + weather", "gbm_weather": "Gradient boosting + weather"}
coords = pd.DataFrame(DISTRICTS, index=["province", "lat", "lon", "pop"]).T[["lat", "lon"]].astype(float)

st.title("Forecasting Monthly Dengue Cases Dashboard in Sri Lanka's Districts")
sel_model = MODEL_NAMES.get(info.get("selected_model", ""), "Random Forest")
st.caption(f"Surveillance window: {d.month.min():%b %Y} - {d.month.max():%b %Y} (48 months, district level). "
           f"Forecasts: {sel_model}, trained on 2007 onwards, with 80% intervals - estimates, not guaranteed outcomes.")
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["Risk map", "Trends", "Clusters", "Forecast", "Model evaluation",
                                              "2026 Forecast / Predictions"])

with tab1:
    metric = st.radio("Colour by", ["incidence_per_100k", "cases"], horizontal=True)
    months = sorted(d.month.unique())
    sel = st.select_slider("Month", options=months, value=months[-1], format_func=lambda x: pd.Timestamp(x).strftime("%b %Y"))
    m = d[d.month == sel].set_index("district")
    c1, c2 = st.columns([3, 1])
    pick_d = c2.selectbox("Select district", sorted(m.index), index=sorted(m.index).index("Colombo"))
    show_pd = c2.checkbox("Show 160 polling divisions (indicative positions)", value=True)
    geo = GEO / "lka_districts_geoboundaries.geojson"
    if geo.exists():
        from config import KEY2NAME, norm_key
        from geo import load_districts, polling_division_points, POLLING_DIVISIONS
        gj = json.loads(geo.read_text())
        for f in gj["features"]:   # id = project district name, e.g. "Colombo District" -> "Colombo"
            f["id"] = KEY2NAME[norm_key(f["properties"]["shapeName"].replace(" District", ""))]
        fig = px.choropleth_map(m.reset_index(), geojson=gj, locations="district", color=metric,
                                   hover_name="district", hover_data={"cases": True, "incidence_per_100k": ":.1f"},
                                   color_continuous_scale="YlOrRd", map_style="carto-positron",
                                   zoom=6.3, center={"lat": 7.8, "lon": 80.7}, opacity=0.85)
        sel_gj = {"type": "FeatureCollection", "features": [f for f in gj["features"] if f["id"] == pick_d]}
        fig.update_layout(map_layers=[{"source": sel_gj, "type": "line", "color": "#2563eb", "line": {"width": 4}}])
        if show_pd:
            P = pd.DataFrame(polling_division_points(load_districts()), columns=["district", "pd", "lon", "lat"])
            P["label"] = P.district + " polling division " + P.pd.astype(str) + " (case data not yet published)"
            fig.add_scattermap(lat=P.lat, lon=P.lon, mode="markers", text=P.label, hoverinfo="text",
                                  marker=dict(size=6, color="#111827"), name="Polling divisions (160)")
        r = m.loc[pick_d]
        c2.metric("Cases", f"{int(r.cases):,}"); c2.metric("Incidence /100k", f"{r.incidence_per_100k:.1f}")
        c2.metric("Polling divisions", POLLING_DIVISIONS[pick_d])
        c2.caption("Dengue cases are published by district only, so polling-division points carry no values yet.")
    else:
        mm = m.join(coords); st.info("No boundary file at data/geo/lka_districts.geojson - showing district centroids.")
        fig = px.scatter_map(mm.reset_index(), lat="lat", lon="lon", size=mm[metric].clip(lower=0.1), color=metric,
                                hover_name="district", color_continuous_scale="YlOrRd", size_max=40,
                                map_style="carto-positron", zoom=6.3, center={"lat": 7.8, "lon": 80.7})
    fig.update_layout(height=620, margin=dict(l=0, r=0, t=0, b=0), showlegend=False)
    c1.plotly_chart(fig, use_container_width=True)

with tab2:
    opts = ["NATIONAL"] + sorted(d.district.unique()); pick = st.selectbox("Area", opts)
    s = d.groupby("month", as_index=False)["cases"].sum() if pick == "NATIONAL" else d[d.district == pick]
    st.plotly_chart(px.line(s, x="month", y="cases", markers=True, title=f"{pick}: monthly cases"), use_container_width=True)

with tab3:
    c = cl.reset_index(); c["lat"] = c.district.map(coords.lat); c["lon"] = c.district.map(coords.lon)
    st.plotly_chart(px.scatter_map(c, lat="lat", lon="lon", color=c.cluster.astype(str), hover_name="district",
                    size=c.mean_incidence_100k.clip(lower=0.1), size_max=35, map_style="carto-positron",
                    zoom=6.3, center={"lat": 7.8, "lon": 80.7}, height=560), use_container_width=True)
    st.dataframe(c.drop(columns=["lat", "lon"]).round(2), use_container_width=True)

with tab4:
    pick = st.selectbox("Area ", ["NATIONAL"] + sorted(d.district.unique()), key="fcarea")
    hist = (d.groupby("month", as_index=False)["cases"].sum() if pick == "NATIONAL" else d[d.district == pick][["month", "cases"]])
    f = fc[fc.district == pick].sort_values("horizon")
    import plotly.graph_objects as go
    fig = go.Figure()
    fig.add_scatter(x=hist.month, y=hist.cases, name="Observed", mode="lines+markers")
    fig.add_scatter(x=f.target_month, y=f.forecast, name="Forecast (1/3/6/12 mo)", mode="markers+lines")
    fig.add_scatter(x=list(f.target_month) + list(f.target_month[::-1]), y=list(f.upper80) + list(f.lower80[::-1]),
                    fill="toself", name="80% interval", line=dict(width=0), opacity=0.25)
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(f[["horizon", "target_month", "forecast", "lower80", "upper80"]].round(0), use_container_width=True)

with tab5:
    if met is None:
        st.info("Run src/forecast.py to produce the Milestone 3 evaluation."); st.dataframe(mt)
    else:
        c1, c2 = st.columns(2)
        split = c1.radio("Split", ["test", "validation"], horizontal=True,
                         help="Validation (targets Dec 2019 - Nov 2022) chose the model; test (Dec 2022 - Nov 2025) is reported once.")
        lv = c2.radio("Level", ["district", "national"], horizontal=True)
        s = met[(met.split == split) & (met.level == lv) & met.model.isin(list(MODEL_NAMES))].copy()
        s["Model"] = s.model.map(MODEL_NAMES)
        sk = px.line(s, x="horizon", y="skill_vs_naive_pct", color="Model", markers=True,
                     labels={"horizon": "Forecast horizon (months)", "skill_vs_naive_pct": "MAE reduction vs seasonal naive (%)"},
                     title="Skill vs the seasonal-naive baseline (above 0 = better than baseline)")
        sk.update_xaxes(tickvals=[1, 3, 6, 12])
        st.plotly_chart(sk, use_container_width=True)
        st.dataframe(s.pivot_table(index="Model", columns="horizon", values="MAE").round(1), use_container_width=True)

with tab6:
    f26_file, meta_file = OUT / "forecast_2026.csv", OUT / "forecast_2026_meta.json"
    if not f26_file.exists():
        st.info("Run src/forecast_2026.py to produce the 2026 outlook.")
    else:
        f26 = pd.read_csv(f26_file, parse_dates=["target_month"])
        f26 = f26[f26.target_month.dt.year == 2026].copy()
        meta = json.loads(meta_file.read_text())
        lo_cut = meta["risk_thresholds_incidence_per_100k"]["moderate_from"]
        hi_cut = meta["risk_thresholds_incidence_per_100k"]["high_from"]
        RISK_COL = {"Low": "#f6d860", "Moderate": "#f08a24", "High": "#c81e1e"}
        st.caption(f"Month-by-month outlook for January - December 2026 from the selected model ({sel_model}), fitted on "
                   f"all reports to {pd.Timestamp(meta['fitted_through']):%B %Y}. Risk level = predicted cases per "
                   f"100,000 per month against all district-months of Dec 2021 - Nov 2025: Low < {lo_cut:.1f} "
                   f"(median) <= Moderate < {hi_cut:.1f} (80th percentile) <= High. Estimates, not guaranteed outcomes.")

        c1, c2, c3 = st.columns([1.2, 1, 1.6])
        area = c1.selectbox("District (or national)", ["NATIONAL"] + sorted(d.district.unique()), key="area26")
        view = c2.radio("View", ["Full year 2026", "Single month"], horizontal=True, key="view26")
        mon26 = sorted(f26.target_month.unique())
        msel = c3.select_slider("Month in 2026", options=mon26, value=mon26[0],
                                format_func=lambda x: pd.Timestamp(x).strftime("%b %Y"), key="month26")

        with st.expander("Scenario settings (for exploring outbreak scenarios)", expanded=False):
            s1, s2 = st.columns(2)
            scen = s1.radio("Scenario", ["Central forecast", "High (upper 80% bound)", "Low (lower 80% bound)"],
                            key="scen26", help="The high and low scenarios are the model's own 80% prediction-interval "
                                               "bounds for each month.")
            mult = s2.slider("What-if adjustment to predicted cases (%)", 50, 300, 100, 10, key="mult26",
                             help="A user assumption, not a model output: e.g. 200% for an epidemic year like 2017 or "
                                  "2019, which the model cannot foresee.")
            st.caption("Weather sliders are not offered: the forecasting model does not use future weather, and in the "
                       "Milestone 3 experiment lagged weather did not improve accuracy significantly (report Section 8.4).")
        col = {"Central forecast": "forecast", "High (upper 80% bound)": "upper80", "Low (lower 80% bound)": "lower80"}[scen]
        f26["value"] = f26[col] * mult / 100
        pops = {k: v[3] for k, v in DISTRICTS.items()}
        pops["NATIONAL"] = sum(pops.values())
        f26["inc"] = f26.value / f26.district.map(pops) * 1e5
        f26["risk"] = pd.cut(f26.inc, [-1, lo_cut, hi_cut, float("inf")], right=False,
                             labels=["Low", "Moderate", "High"]).astype(str)
        if scen != "Central forecast" or mult != 100:
            st.warning(f"Scenario view: {scen.lower()}, adjusted to {mult}% - not the central forecast.")

        row = f26[(f26.district == area) & (f26.target_month == msel)].iloc[0]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(f"Predicted cases, {pd.Timestamp(msel):%b %Y}", f"{row.value:,.0f}",
                  help=f"Central forecast {row.forecast:,.0f}; 80% interval {row.lower80:,.0f} - {row.upper80:,.0f}")
        m2.metric("Risk level" + (" (national average)" if area == "NATIONAL" else ""), row.risk,
                  help=f"{row.inc:.1f} predicted cases per 100,000")
        m3.metric(f"2021-25 average for {pd.Timestamp(msel):%B}", f"{row.hist_avg_same_month:,.0f}")
        diff = (row.value - row.hist_avg_same_month) / row.hist_avg_same_month * 100 if row.hist_avg_same_month else float("nan")
        m4.metric("Difference from 2021-25 average", f"{diff:+.0f}%", delta=f"{row.value - row.hist_avg_same_month:+,.0f} cases",
                  delta_color="inverse")

        left, right = st.columns([1.1, 1])
        mm = f26[(f26.target_month == msel) & (f26.district != "NATIONAL")]
        gfile = GEO / "lka_districts_geoboundaries.geojson"
        if gfile.exists():
            from config import KEY2NAME, norm_key
            gj6 = json.loads(gfile.read_text())
            for ft in gj6["features"]:
                ft["id"] = KEY2NAME[norm_key(ft["properties"]["shapeName"].replace(" District", ""))]
            rm = px.choropleth_map(mm, geojson=gj6, locations="district", color="risk", color_discrete_map=RISK_COL,
                                   category_orders={"risk": ["Low", "Moderate", "High"]}, hover_name="district",
                                   hover_data={"value": ":,.0f", "inc": ":.1f", "risk": True, "district": False},
                                   labels={"value": "Predicted cases", "inc": "Per 100,000", "risk": "Risk level"},
                                   map_style="carto-positron", zoom=6.2, center={"lat": 7.8, "lon": 80.7}, opacity=0.8)
            if area != "NATIONAL":
                sel6 = {"type": "FeatureCollection", "features": [ft for ft in gj6["features"] if ft["id"] == area]}
                rm.update_layout(map_layers=[{"source": sel6, "type": "line", "color": "#2563eb", "line": {"width": 4}}])
            rm.update_layout(height=560, margin=dict(l=0, r=0, t=30, b=0), title=f"Predicted risk level, {pd.Timestamp(msel):%B %Y}",
                             legend=dict(title="Risk level", orientation="h", y=0.01, x=0.01))
            left.plotly_chart(rm, use_container_width=True)
        left.caption("Cases are published only by district, so the 160 electoral (polling) divisions cannot be "
                     "forecast separately: each division takes the risk level of its district.")

        g = f26[f26.district == area].sort_values("target_month")
        if view == "Full year 2026":
            import plotly.graph_objects as go
            tr = go.Figure()
            tr.add_bar(x=g.target_month, y=g.hist_avg_same_month, name="2021-25 average, same month",
                       marker_color="#c9d6ea")
            tr.add_scatter(x=list(g.target_month) + list(g.target_month[::-1]),
                           y=list(g.upper80 * mult / 100) + list(g.lower80[::-1] * mult / 100), fill="toself",
                           line=dict(width=0), fillcolor="rgba(235,104,52,0.18)", name="80% interval", hoverinfo="skip")
            tr.add_scatter(x=g.target_month, y=g.value, mode="lines+markers", name="2026 prediction",
                           line=dict(color="#eb6834", width=3),
                           marker=dict(size=11, color=[RISK_COL[r] for r in g.risk], line=dict(color="#333", width=1)))
            tr.add_vline(x=pd.Timestamp(msel), line_dash="dot", line_color="#555")
            tr.update_layout(title=f"{area}: predicted monthly cases, 2026 (markers coloured by risk level)",
                             height=560, margin=dict(l=0, r=0, t=40, b=0), legend=dict(orientation="h", y=-0.12),
                             yaxis_title="Cases per month")
            right.plotly_chart(tr, use_container_width=True)
            tbl = g[["target_month", "value", "lower80", "upper80", "risk", "hist_avg_same_month"]].copy()
            tbl["target_month"] = tbl.target_month.dt.strftime("%b %Y")
            tbl[["lower80", "upper80"]] = tbl[["lower80", "upper80"]] * mult / 100
            tbl["vs 2021-25 avg"] = ((tbl.value - tbl.hist_avg_same_month) / tbl.hist_avg_same_month * 100).round(0).astype(int).astype(str) + "%"
            st.dataframe(tbl.rename(columns={"target_month": "Month", "value": "Predicted cases", "lower80": "Lower 80%",
                                             "upper80": "Upper 80%", "risk": "Risk level",
                                             "hist_avg_same_month": "2021-25 avg (same month)"}).round(0),
                         use_container_width=True, hide_index=True)
        else:
            rk = mm.sort_values("inc", ascending=True)
            hb = px.bar(rk, x="inc", y="district", orientation="h", color="risk", color_discrete_map=RISK_COL,
                        category_orders={"risk": ["Low", "Moderate", "High"]},
                        labels={"inc": "Predicted cases per 100,000", "district": "", "risk": "Risk level"},
                        title=f"District hotspot ranking, {pd.Timestamp(msel):%B %Y}")
            hb.add_vline(x=lo_cut, line_dash="dot", line_color="#999"); hb.add_vline(x=hi_cut, line_dash="dot", line_color="#999")
            hb.update_layout(height=560, margin=dict(l=0, r=0, t=40, b=0), legend=dict(orientation="h", y=-0.1))
            right.plotly_chart(hb, use_container_width=True)
            tbl = mm.sort_values("inc", ascending=False)[["district", "value", "inc", "risk", "hist_avg_same_month"]].copy()
            tbl[["value", "hist_avg_same_month"]] = tbl[["value", "hist_avg_same_month"]].round(0)
            tbl["vs 2021-25 avg"] = ((tbl.value - tbl.hist_avg_same_month) / tbl.hist_avg_same_month * 100).round(0).astype(int).astype(str) + "%"
            st.dataframe(tbl.rename(columns={"district": "District", "value": "Predicted cases", "inc": "Per 100,000",
                                             "risk": "Risk level", "hist_avg_same_month": "2021-25 avg (same month)"}).round(1),
                         use_container_width=True, hide_index=True)
