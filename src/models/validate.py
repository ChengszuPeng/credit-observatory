import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from statsmodels.stats.proportion import proportion_confint

from src.analytics.risk import regime


def factor(a):
    z = a[["BBB", "BB", "CCC", "HY", "IG"]].dropna().diff().dropna()
    if len(z) < 60:
        return pd.Series(dtype=float), np.nan
    m = PCA(1).fit(StandardScaler().fit_transform(z))
    v = m.components_[0]
    return pd.Series(
        v * np.sign(v.sum()), index=z.columns
    ), m.explained_variance_ratio_[0]


def validate(f, a):
    # At close t, use only prior-session predictors. Outcomes start on t+1.
    d = f[["Spread", "Δ20", "Z252", "Drawdown", "Core"]].join(a.VIX).shift(1)
    d["Loss"] = f.Nasdaq.shift(-21).rolling(21).min() / f.Nasdaq - 1
    d["End"] = f.index.to_series().shift(-21)
    d = d.loc["1991":].iloc[::21].dropna()
    d["Hit"] = (d.Loss <= -0.08).astype(int)
    features = ["Spread", "Δ20", "Z252", "Drawdown", "VIX"]
    folds = []
    for year, test in d.groupby(d.index.year):
        train = d[d.End < test.index.min()]
        if len(train) < 72 or train.Hit.sum() < 5:
            continue
        out = test.copy()
        out["Broad"] = f.Monitor.shift(1).reindex(out.index)
        out["HY eligible"] = (
            a.HY.reindex(f.index).notna().cumsum().shift(1).reindex(out.index) >= 252
        )
        out["Baseline"] = train.Hit.mean()
        for k, m in [
            (
                "Equity + VIX",
                make_pipeline(StandardScaler(), LogisticRegression(alpha=5)),
            ),
            ("Logit", make_pipeline(StandardScaler(), LogisticRegression(alpha=5))),
            (
                "Tree",
                DecisionTreeClassifier(
                    max_depth=2, min_samples_leaf=25, random_state=7
                ),
            ),
        ]:
            cols = ["Drawdown", "VIX"] if k == "Equity + VIX" else features
            m.fit(train[cols], train.Hit)
            out[k] = m.predict_proba(test[cols])[:, 1]
        out["Train end"] = train.End.max()
        folds.append(out)
    if not folds:
        return (pd.DataFrame(),) * 3
    o = pd.concat(folds)
    rows = {}
    for name in ["Baseline", "Equity + VIX", "Logit", "Tree"]:
        rows[name] = [
            roc_auc_score(o.Hit, o[name]) if o.Hit.nunique() > 1 else np.nan,
            average_precision_score(o.Hit, o[name]),
            brier_score_loss(o.Hit, o[name]),
        ]
    g = o.groupby(regime(o.Core), observed=False).Hit.agg(["size", "sum", "mean"])
    g.columns = ["Windows", "Hits", "Rate"]
    for i, row in g.iterrows():
        if row.Windows:
            g.loc[i, ["Lower", "Upper"]] = proportion_confint(
                row.Hits, row.Windows, method="wilson"
            )
    return o, pd.DataFrame(rows, index=["ROC AUC", "Avg precision", "Brier"]).T, g


def accuracy(o):
    signal = o.Core > 50
    hit = o.Hit.eq(1)
    return pd.Series(
        {
            "Alerts": signal.sum(),
            "False positives": (signal & ~hit).sum(),
            "Misses": (~signal & hit).sum(),
            "Precision": hit[signal].mean(),
            "Recall": signal[hit].mean(),
            "Accuracy": (signal == hit).mean(),
            "Rank ρ vs loss magnitude": spearmanr(o.Core, -o.Loss).statistic,
        }
    )


def recent_bands(o):
    recent = o[o["HY eligible"] & o.Broad.notna()]
    return (
        recent.groupby(regime(recent.Broad), observed=False)
        .Hit.agg(["size", "sum", "mean"])
        .rename(columns={"size": "Windows", "sum": "Hits", "mean": "Rate"})
    )
