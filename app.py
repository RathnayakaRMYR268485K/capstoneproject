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
tab1, tab2, tab3, tab4, tab5 = st.tabs(["Risk map", "Trends", "Clusters", "Forecast", "Model evaluation"])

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
