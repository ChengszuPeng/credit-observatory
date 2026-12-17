import pandas as pd
import streamlit as st

from src.analytics.risk import PERIODS, indicators, periods
from src.data.store import OAS
from src.visualization.ui import line, table

st.title("Historical Crisis Comparison")
a, f = st.session_state.market, st.session_state.features
l, r = st.columns(2)
k = l.selectbox("Credit measure", ["Baa-Aaa", "Baa-10Y", "EBP", *OAS])
mode = r.radio(
    "Scale", ["Basis points", "Start = 100", "Z252", "Percentile"], horizontal=True
)
v = indicators(a[k])
curves = {}
for name, (lo, hi) in PERIODS.items():
    z = v.loc[lo:hi, mode if mode in v else "Spread"].reset_index(drop=True)
    if z.dropna().empty:
        st.caption(name + " • no eligible observations")
        continue
    if mode == "Start = 100":
        z = z / z.iloc[0] * 100
    curves[name] = z
if curves:
    line(
        pd.DataFrame(curves),
        k + "   /   " + mode,
        mode,
        "Observations since period start",
    )
st.caption(
    "1997–2002  /  2005–2009  /  2024 onward. EBP is monthly. OAS has limited history. Below, drawdowns reset at each period start and spreads use Baa–Aaa."
)
table(periods(f), "cycles")
