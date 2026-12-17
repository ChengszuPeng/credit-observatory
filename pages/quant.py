import plotly.express as px
import streamlit as st

from src.analytics.risk import events, lagged
from src.models.validate import accuracy, factor, recent_bands, validate
from src.visualization.ui import line, table

st.title("Quantitative Research")
a, f = st.session_state.market, st.session_state.features
t, u, v = st.tabs(["Dependence", "Event study", "Walk-forward"])
with t:
    start = st.slider("Start year", 1990, 2026, 1997)
    b = f.loc[str(start) :]
    n = st.slider("Lag range", 5, 90, 30)
    line(
        lagged(b, n),
        "Baa–Aaa daily changes vs Nasdaq returns",
        "Pearson r",
        "Positive lag = credit first",
        True,
    )
    line(b.Correlation, "63-session rolling correlation")
    d = a.loc[
        str(start) :, ["HY", "IG", "Baa-Aaa", "VIX", "Curve", "Nasdaq", "SP500"]
    ].dropna(how="all")
    d = d.reindex(b.index)
    diff = d.diff()
    for k in ["Nasdaq", "SP500"]:
        diff[k] = d[k].pct_change(fill_method=None)
    st.plotly_chart(
        px.imshow(
            diff.corr(min_periods=60),
            zmin=-1,
            zmax=1,
            color_continuous_scale="RdBu_r",
            text_auto=".2f",
            title="Daily changes and equity returns • pairwise overlap",
        )
    )
    pc, var = factor(a)
    if len(pc):
        st.write(
            f"First principal component • {var:.1%} of standardized OAS change variance, full available history"
        )
        table(pc.to_frame("Loading"), "pca")
with u:
    e = events(f)
    st.caption(
        "First 20-observation widening ≥10 bp in the 126 sessions up to each anchor. Lead in calendar days. Blank means no signal. Trough is relative to anchor close."
    )
    table(e, "events")
    if len(e):
        name = st.selectbox("Event", e.index)
        i = f.index.get_loc(e.loc[name, "Anchor"])
        z = f.iloc[i - 126 : i + 64][["Spread", "Nasdaq"]]
        z.index = range(-126, len(z) - 126)
        line(z / z.loc[0] * 100, name, "Anchor = 100", "Sessions relative to anchor")
with v:
    o, m, g = validate(f, a)
    if o.empty:
        st.warning("Insufficient history for validation.")
    else:
        st.caption(
            "Next 21 closes fall ≥8% from origin • annual expanding fits • disjoint windows • Core >50 alert • 95% Wilson bounds"
        )
        for name, d in [
            ("Model metrics", m),
            ("Core regimes", g),
            ("Monitor since HY warm-up", recent_bands(o)),
            ("Alert audit", accuracy(o).to_frame("Value")),
            ("Predictions", o),
        ]:
            st.subheader(name)
            table(d, name)
