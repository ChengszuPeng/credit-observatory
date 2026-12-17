import pandas as pd
import streamlit as st

from src.data.store import frequency, tech
from src.visualization.ui import table

st.title("Data Quality and Sources")
q = st.session_state.catalog.copy()
q["stale"] = [
    pd.isna(t)
    or (pd.Timestamp.now() - t).days > {"Q": 200, "M": 80, "W": 18}.get(frequency(k), 6)
    for k, t in zip(q.series, q["last"])
]
st.caption(
    "Missing counts blank provider rows. Quarterly and monthly dates label periods. Stale limits in calendar days are 6 daily, 18 weekly, 80 monthly and 200 quarterly."
)
table(q.set_index("series"), "provenance")
st.write(
    "Restricted data remains local. Review source terms before export or publication. No issuer default series is included. Bank delinquencies measure a different population."
)
table(tech()[["issuer", "year", "source"]], "filing_sources")
