from pathlib import Path

import numpy as np
import pandas as pd
import yaml

CFG = yaml.safe_load(Path("config.yaml").read_text())
LABELS = ["Low Risk", "Moderate Risk", "Elevated Risk", "Severe Stress"]
PERIODS = {
    "Dot-com": ("1997", "2002"),
    "GFC": ("2005", "2009"),
    "Current": ("2024", None),
}


def rank(x, n=252):
    return x.expanding(min_periods=n).rank(pct=True) * 100


def regime(x):
    return pd.cut(x, [-1, *CFG["thresholds"], 100], labels=LABELS)


def indicators(x):
    x = x.dropna()
    f = x.to_frame("Spread")
    for n in [5, 20, 60, 252]:
        f[f"Δ{n}"] = x.diff(n)
    for n in [60, 252, 756]:
        r = x.rolling(n)
        f[f"Z{n}"] = (x - r.mean()) / r.std().replace(0, np.nan)
    f["Velocity"] = x.diff(5) / 5
    f["Acceleration"] = f.Velocity.diff(5) / 5
    f["Percentile"] = rank(x)
    return f


def aligned(s, idx, lag=0, age=0, n=252):
    v = rank(s.dropna(), n)
    v.index += pd.Timedelta(days=lag)
    return v.reindex(idx, method="ffill", tolerance=pd.Timedelta(days=age))


def weighted(f, weights, minimum=0.5):
    w = pd.Series(weights, dtype=float).reindex(f.columns)
    if w.isna().any() or (w < 0).any() or w.sum() <= 0:
        raise ValueError("Check configured weights")
    denom = f.notna().astype(float).dot(w)
    return (f.mul(w).sum(axis=1) / denom).where(denom >= minimum * w.sum()).clip(0, 100)


def research(a):
    eq = a.Nasdaq.dropna()
    x = a["Baa-Aaa"].reindex(eq.index)
    f = indicators(x).reindex(eq.index)
    f["Nasdaq"] = eq
    f["Return"] = eq.pct_change()
    f["Drawdown"] = 100 * (eq / eq.cummax() - 1)
    f["Correlation"] = x.diff().rolling(63, min_periods=45).corr(f.Return)
    f["Divergence"] = ((f["Δ20"] >= 10) & (eq.diff(20) >= 0)).astype(float).where(
        f["Δ20"].notna() & eq.diff(20).notna()
    ) * 100
    p = pd.DataFrame(
        {
            "Baa-Aaa": f.Percentile,
            "Momentum": rank(f["Δ20"]),
            "VIX": aligned(a.VIX, f.index),
            "Inversion": aligned(-a.Curve, f.index, 0, 4),
            "Divergence": f.Divergence,
        }
    )
    f["Core"] = weighted(p, CFG["weights"], 1)
    for k in ["HY", "IG"]:
        p[k] = aligned(a[k].reindex(eq.index), f.index)
    p["NFCI"] = aligned(a.NFCI, f.index, 7, 12, 52)
    p["EBP"] = aligned(a.EBP, f.index, 50, 42, 24)
    p["CDS"] = aligned(a.get("CDX_IG", a.Nasdaq * np.nan), f.index)
    f["Monitor"] = weighted(p, CFG["weights"]).where(f.Spread.notna())
    f["Regime"] = regime(f.Monitor)
    return f.loc["1990":], p.loc["1990":]


def events(f):
    rows = []
    for name, d in CFG["events"].items():
        b = f.loc[:d].tail(127)
        h = f.loc[d:].head(64)
        if len(b) < 127 or len(h) < 64 or b.index[-1] != pd.Timestamp(d):
            continue
        signals = b[b["Δ20"] >= 10]
        rows.append(
            [
                name,
                d,
                b.Spread.asof(d),
                b.Core.iloc[-1],
                b.Spread.asof(d) - b.Spread.iloc[-61],
                (pd.Timestamp(d) - signals.index[0]).days if len(signals) else np.nan,
                100 * (h.Nasdaq.min() / h.Nasdaq.iloc[0] - 1),
            ]
        )
    return pd.DataFrame(
        rows,
        columns=[
            "Event",
            "Anchor",
            "Spread bp",
            "Core",
            "60d Δ bp",
            "Lead days",
            "63d trough %",
        ],
    ).set_index("Event")


def periods(f):
    rows = {}
    for label, (start, end) in PERIODS.items():
        b = f.loc[start:end]
        rows[label] = {
            "Median bp": b.Spread.median(),
            "Max bp": b.Spread.max(),
            "Max drawdown %": 100 * (b.Nasdaq / b.Nasdaq.cummax() - 1).min(),
            "Median core": b.Core.median(),
        }
    return pd.DataFrame(rows).T


def lagged(f, n):
    x = f.Spread.diff()
    return pd.Series(
        {i: x.corr(f.Return.shift(-i)) for i in range(-n, n + 1)}, name="Correlation"
    )
