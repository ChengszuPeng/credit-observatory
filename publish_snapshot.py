"""Build the browser dashboard from a local snapshot without private series."""

import json
from pathlib import Path

import pandas as pd
import plotly.io as pio

from src.analytics.risk import (
    CFG,
    PERIODS,
    events,
    indicators,
    lagged,
    periods,
    research,
)
from src.data.store import NAMES, load, tech
from src.models.validate import accuracy, factor, recent_bands, validate
from src.visualization.ui import quotes


def rows(frame):
    return json.loads(
        frame.to_json(
            orient="split", date_format="iso", double_precision=4, index=False
        )
    )


def table(frame, name):
    return rows(frame.rename_axis(name).reset_index())


def daily(d):
    b = d.dropna(how="all").copy()
    b["Date"] = b.index.strftime("%Y-%m-%d")
    return rows(b.reset_index(drop=True))


def main():
    a, q = load()
    a = a[[*NAMES.values(), "Baa-Aaa", "Baa-10Y", "Curve"]].dropna(how="all")
    q = q[q.series.isin(NAMES.values())].copy()
    f, p = research(a)
    w = pd.Series(CFG["weights"])
    s = p.iloc[-1]
    parts = pd.DataFrame(
        {"Weight": w, "Signal": s, "Points": w * s / w[s.dropna().index].sum()}
    )
    o, m, g = validate(f, a)
    pc, var = factor(a)
    e = events(f)
    last = f.iloc[-1]
    public = [
        "Baa-Aaa",
        "Baa-10Y",
        "Curve",
        "UST10",
        "UST2",
        "FedFunds",
        "EBP",
        "NFCI",
        "ANFCI",
        "Debt",
        "Delinquency",
    ]
    tape = quotes(a[public])
    tape["As of"] = tape["As of"].astype(str)
    q["first"] = q["first"].dt.strftime("%Y-%m-%d")
    q["last"] = q["last"].dt.strftime("%Y-%m-%d")
    data = {
        "template": pio.templates["plotly_dark"].to_plotly_json(),
        "date": str(f.index[-1].date()),
        "regime": str(last.Regime),
        "metrics": [
            round(last[k], 1) for k in ["Monitor", "Core", "Spread", "Drawdown"]
        ],
        "tape": table(tape, "Series"),
        "components": table(parts, "Factor"),
        "history": daily(
            f[["Monitor", "Core", "Correlation"]]
            .join(a[["Baa-Aaa", "Baa-10Y", "Curve"]])
            .loc["1990":]
        ),
        "periods": table(periods(f), "Cycle"),
        "events": table(e, "Event"),
        "alerts": table(
            f.loc[
                (f.Divergence == 100) | (f.Z252 >= 2),
                ["Spread", "Δ20", "Z252", "Divergence", "Drawdown", "Core"],
            ]
            .tail(50)
            .iloc[::-1],
            "Date",
        ),
        "audit": table(accuracy(o).to_frame("Value"), "Metric"),
        "models": table(m, "Model"),
        "bands": table(g, "Core"),
        "recent": table(recent_bands(o), "Monitor"),
        "predictions": table(
            o[["End", "Hit", "Baseline", "Equity + VIX", "Logit", "Tree"]].iloc[::-1],
            "Date",
        ),
        "loadings": table(pc.to_frame("Loading"), "OAS"),
        "variance": round(var * 100, 1),
        "catalog": rows(
            q[
                [
                    "series",
                    "source",
                    "unit",
                    "frequency",
                    "first",
                    "last",
                    "observations",
                    "missing",
                    "terms",
                    "link",
                ]
            ]
        ),
        "filings": rows(tech()),
        "cycles": {},
        "momentum": {},
        "study": {},
        "dependence": {},
    }
    for k in ["Baa-Aaa", "Baa-10Y", "EBP"]:
        v = indicators(a[k])
        data["cycles"][k] = {}
        for name, (lo, hi) in PERIODS.items():
            d = v.loc[lo:hi, ["Spread", "Z252", "Percentile"]].copy()
            d["Indexed"] = 100 * d.Spread / d.Spread.iloc[0]
            d["Date"] = d.index.strftime("%Y-%m-%d")
            data["cycles"][k][name] = rows(d)
    for k in ["Baa-Aaa", "Baa-10Y", "Curve"]:
        data["momentum"][k] = table(indicators(a[k].reindex(f.index)).tail(252), "Date")
    for name, t in [*e.Anchor.items(), ("Current", data["date"])]:
        i = f.index.get_loc(t)
        d = f.iloc[i - 126 : i + 64][["Spread", "Nasdaq"]]
        d = d / d.iloc[126] * 100
        d.index = range(-126, len(d) - 126)
        data["study"][name] = table(d, "Session")
    for year in range(1990, f.index[-1].year + 1):
        b = f.loc[str(year) :]
        d = a[["HY", "IG", "Baa-Aaa", "VIX", "Curve", "Nasdaq", "SP500"]].reindex(
            b.index
        )
        z = d.diff()
        for k in ["Nasdaq", "SP500"]:
            z[k] = d[k].pct_change(fill_method=None)
        data["dependence"][year] = {
            "lags": table(lagged(b, 90).to_frame(), "Lag"),
            "corr": rows(z.corr(min_periods=60)),
        }
    Path("docs/snapshot.json").write_text(
        json.dumps(data, allow_nan=False, separators=(",", ":"))
    )


if __name__ == "__main__":
    main()
