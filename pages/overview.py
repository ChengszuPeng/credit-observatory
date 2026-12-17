import streamlit as st

from src.visualization.ui import line, quotes, table

st.title("Market Overview")
a, f = st.session_state.market, st.session_state.features
if not f.empty:
    r = f.iloc[-1]
    for col, (name, k) in zip(
        st.columns(4),
        [
            ("Monitor / 100", "Monitor"),
            ("Fixed core", "Core"),
            ("Baa–Aaa · bp", "Spread"),
            ("Nasdaq drawdown · %", "Drawdown"),
        ],
    ):
        col.metric(name, f"{r[k]:.1f}" if r[k] == r[k] else "—")
    st.caption(
        f"{f.index[-1]:%d %b %Y}    •    {r.Regime}    •    Monitor weights vary with coverage. Use Core across cycles."
    )
start = (
    st.segmented_control(
        "Display from",
        ["1997", "2005", "2020", "2024", "2026"],
        default="2024",
        selection_mode="single",
    )
    or "2024"
)
l, r = st.columns(2)
with l:
    line(a.loc[start:, ["HY", "IG", "Baa-Aaa"]], "Corporate spreads", "bp")
with r:
    line(f.loc[start:, ["Monitor", "Core"]], "Risk scores", "points")
st.subheader("Market tape")
st.caption(
    "Changes in displayed units over 1, 5 and 20 observations for business-day series. CDS requires licensed input. Debt is nonfinancial corporate debt. Delinquency covers bank C&I loans."
)
table(quotes(a), "quotes")
st.download_button(
    "Export market history", a.dropna(how="all").to_csv().encode(), "market.csv"
)
