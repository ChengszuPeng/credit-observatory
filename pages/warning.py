import pandas as pd
import streamlit as st

from src.analytics.risk import CFG, indicators
from src.visualization.ui import line, table

st.title("Early Warning System")
f, p, a = st.session_state.features, st.session_state.parts, st.session_state.market
if f.empty:
    st.stop()
w = pd.Series(CFG["weights"])
s = p.iloc[-1]
t = pd.DataFrame(
    {"Weight": w, "Signal": s, "Points": w * s / w[s.dropna().index].sum()}
)
st.caption(
    "Latest Nasdaq session • blank signals excluded • expanding percentiles except binary divergence"
)
table(t, "components")
k = st.selectbox("Momentum series", ["Baa-Aaa", "HY", "IG", "BBB", "BB", "CCC"])
v = indicators(a[k].reindex(f.index))
line(v.tail(252)[["Δ5", "Δ20", "Δ60"]], k + "   /   widening", "bp")
table(v.tail(20).sort_index(ascending=False), "momentum")
st.caption(
    "Velocity measures bp per session over five observations. Acceleration measures change in velocity per session. Flags use Baa–Aaa."
)
table(
    f.loc[
        (f.Divergence == 100) | (f.Z252 >= 2),
        ["Spread", "Δ20", "Z252", "Divergence", "Drawdown", "Core"],
    ]
    .tail(50)
    .iloc[::-1],
    "alerts",
)
