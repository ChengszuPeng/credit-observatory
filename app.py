import pandas as pd
import plotly.io as pio
import streamlit as st

from src.analytics.risk import research
from src.data.store import OUT, load

st.set_page_config(page_title="Credit Observatory", layout="wide")
pio.templates.default = "plotly_dark"
st.markdown(
    """<style>.block-container{max-width:1460px;padding-top:2.4rem} [data-testid=stMetric]{border:1px solid #26384d;background:#101c2b;border-radius:10px;padding:14px} [data-testid=stMetricValue]{font-family:monospace;color:#54ddc8} h1{letter-spacing:-1px}</style>""",
    unsafe_allow_html=True,
)
if not (OUT / "market.parquet").exists():
    st.info("Initialize the database with python update.py")
    st.stop()


@st.cache_data
def snapshot(version):
    a, q = load()
    return a, q, *research(a)


a, q, f, p = snapshot((OUT / "market.parquet").stat().st_mtime_ns)
st.session_state.update({"market": a, "catalog": q, "features": f, "parts": p})
st.sidebar.markdown("### ◈ Credit Observatory")
names = [
    "Market Overview",
    "Historical Crisis Comparison",
    "CDS Monitor",
    "Early Warning System",
    "Quantitative Research",
    "Technology Sector Analysis",
    "Data Quality and Sources",
]
page = st.navigation(
    [
        st.Page("pages/" + key + ".py", title=name)
        for key, name in zip(
            ["overview", "history", "cds", "warning", "quant", "tech", "sources"], names
        )
    ]
)
st.sidebar.caption("US MARKETS  /  LOCAL SNAPSHOT")
if not f.empty:
    st.sidebar.write("Nasdaq through " + str(f.index[-1].date()))
    if (pd.Timestamp.now() - f.index[-1]).days > 5:
        st.warning("Equity calendar is stale. Refresh the snapshot.")
st.sidebar.caption("Research only • Scores are relative indicators, not probabilities.")
st.caption("CREDIT OBSERVATORY     /     RESEARCH DESK     •     US")

page.run()
