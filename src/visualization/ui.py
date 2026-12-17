import pandas as pd
import plotly.express as px
import streamlit as st

from src.data.store import frequency, unit

COLORS = ["#33dac1", "#ffb561", "#90aaff", "#f283a3", "#a8d478", "#cbb5ff"]


def line(d, title, y="", x="", bar=False):
    if isinstance(d, pd.Series):
        d = d.to_frame()
    d = d.dropna(how="all")
    if d.empty:
        st.caption(title + " • insufficient observations")
        return
    fig = (px.bar if bar else px.line)(d, color_discrete_sequence=COLORS)
    fig.update_layout(
        title=title,
        height=350,
        hovermode="x unified",
        legend={"orientation": "h", "title": "", "y": -0.2},
        margin={"l": 5, "r": 10, "t": 55, "b": 10},
        yaxis_title=y,
        xaxis_title=x,
    )
    fig.update_yaxes(gridcolor="#253349")
    st.plotly_chart(fig, width="stretch", theme=None)


def table(d, key):
    st.dataframe(d.round({k: 3 for k in d.select_dtypes("number")}), width="stretch")
    st.download_button(
        "Export CSV", d.to_csv().encode(), key + ".csv", "text/csv", key=key
    )


def quotes(a):
    rows = {}
    for k in a:
        x = a[k].dropna()
        if x.empty:
            continue
        rows[k] = [
            x.index[-1].date(),
            unit(k),
            x.iloc[-1],
            *[
                x.iloc[-1] - x.iloc[-n - 1]
                if len(x) > n and frequency(k) == "D"
                else None
                for n in (1, 5, 20)
            ],
        ]
    return pd.DataFrame.from_dict(
        rows, orient="index", columns=["As of", "Unit", "Last", "Δ1", "Δ5", "Δ20"]
    )
