import streamlit as st

from src.data.store import tech
from src.visualization.ui import line, table

st.title("Technology Sector Analysis")
d = tech()
st.caption(
    "Annual filings • USD millions • Microsoft June and Meta December fiscal years. Total cash capex includes non-AI investment. FCF excludes lease principal."
)
k = st.selectbox("Issuer", d.issuer.unique())
z = d[d.issuer == k].set_index("year")
z.index = z.index.astype(str)
line(
    z[["Capex", "FCF", "LT debt incl current"]],
    k + "   /   investment and funding",
    "USD mn",
    bar=True,
)
table(z, "fundamentals")
x = st.session_state.market.filter(regex="^CDS_" + k + "_5Y$")
if x.empty:
    st.info("No licensed 5Y CDS for " + k)
else:
    line(x, k + " 5Y CDS", "bp")
st.write(
    "Compare debt growth with free cash flow and operating income divided by interest expense. Financing is fungible. These issuers cannot represent the historical technology universe."
)
