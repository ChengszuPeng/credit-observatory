import streamlit as st

from src.data.store import RAW, build, cds
from src.visualization.ui import line, quotes, table

st.title("CDS Monitor")
a = st.session_state.market
st.caption(
    "Licensed spread quotes only • CDX HY price points and upfront amounts are unsupported."
)
u = st.file_uploader(
    "CSV with date,instrument,bps • CDX_IG, CDX_HY or CDS_MSFT_5Y", type="csv"
)
if u:
    try:
        d = cds(u)
        st.dataframe(d.tail())
        if st.button("Replace local CDS history with this file"):
            (RAW / "cds.csv").write_bytes(u.getvalue())
            build()
            st.rerun()
    except ValueError as e:
        st.error(str(e))
d = a.filter(regex="^CD[SX]_")
if d.empty:
    st.info(
        "No CDX or single-name CDS loaded. Bond OAS is available on Market Overview."
    )
else:
    table(quotes(d), "derivatives")
    line(d, "Credit protection", "bp")
