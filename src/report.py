import re
from html import escape
from pathlib import Path

import pandas as pd

from src.analytics.risk import CFG, events, lagged, periods, research
from src.data.store import OUT, tech, unit
from src.models.validate import accuracy, factor, recent_bands, validate
from src.visualization.figure import comparison


def tab(d):
    return (
        "<div>"
        + d.to_html(
            float_format=lambda n: f"{n:,.3f}", na_rep="—", border=0, render_links=True
        )
        + "</div>"
    )


def publish(a, q):
    f, p = research(a)
    if f.Monitor.dropna().empty:
        print("Insufficient history for report. See the source catalog.")
        return
    t = f.Monitor.last_valid_index()
    b = f.loc[t]
    e = events(f)
    o, m, g = validate(f, a)
    _pc, var = factor(a)
    z = tech()
    f.to_parquet(OUT / "signals.parquet")
    o.to_csv(OUT / "predictions.csv")
    recent = {}
    for k in [
        "HY",
        "IG",
        "BBB",
        "BB",
        "CCC",
        "Baa-Aaa",
        "Baa-10Y",
        "Curve",
        "VIX",
        "EBP",
        "NFCI",
        "Debt",
        "Delinquency",
        *a.filter(regex="^CD[SX]_").columns,
    ]:
        x = a[k].loc[:t].dropna()
        if len(x):
            recent[k] = [x.index[-1].date(), x.iloc[-1], unit(k)]
    html = (
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Credit Observatory | Cycle review</title><style>
    body{max-width:970px;margin:4% auto;padding:0 4%;color:#14293c;font:17px/1.6 system-ui}
    header{background:#102638;color:white;padding:4%;border-top:6px solid #25c6af}
    h1{font-size:clamp(28px,4vw,46px);line-height:1.13;letter-spacing:-1px}h2{margin:2em 0 .4em;border-top:1px solid #bfd0d5;padding-top:1em}
    strong,a,small{color:#007769}small{letter-spacing:2px;color:#66e8cb}div{overflow:auto}
    table{border-collapse:collapse;width:100%;font:13px/1.6 ui-monospace,monospace;white-space:nowrap;text-align:right}
    th,td{padding:7px 10px;border-bottom:1px solid #e2e9ed}thead{background:#15334a;color:white}tbody th{text-align:left}tr:nth-child(even){background:#f1f6f7}
    @media print{body{font-size:12px}table{font-size:9px}th,td{padding:3px}h2{break-after:avoid}tr{break-inside:avoid}}
    </style>"""
        + f"""<header><small>US CREDIT  /  CYCLE REVIEW   •   {t:%d %b %Y}</small>
    <h1>How much warning did corporate spreads give?</h1>
    Monitor {b.Monitor:.1f} / 100 &nbsp; · &nbsp; {b.Regime} &nbsp; · &nbsp; Fixed core {b.Core:.1f} / 100</header>
    <h2>Executive assessment</h2>
    <p>Moody’s Baa–Aaa gap closed at <strong>{b.Spread:.0f} bp</strong>, a {b["Δ20"]:+.0f} bp move over 20 joint observations. The Nasdaq Composite was {abs(b.Drawdown):.1f}% below its running high. The broad gauge lies {abs(b.Monitor - b.Core):.1f} points {"above" if b.Monitor > b.Core else "below"} the comparable historical core. Neither score estimates crisis probability.</p>
    <p>The gap ranks at percentile {b.Percentile:.1f} since the common yield history began. HY and IG rank at {p.at[t, "HY"]:.1f} and {p.at[t, "IG"]:.1f} within much shorter samples. A high reading against three recent years can coexist with a narrow long-run quality gap. A drawdown already under way also limits what today's readings can establish about advance warning.</p>
    <h2>01 &nbsp; Three investment cycles</h2>
    <p>Dot-com covers 1997–2002, GFC covers 2005–09 and Current starts in 2024. Nasdaq drawdowns reset at each period start. Maximum spreads include the aftermath of peaks and cannot be interpreted as pre-crisis readings.</p><h3>Monthly median quality gap · basis points</h3>{comparison(f)}{tab(periods(f))}
    <p>The table below measures the first widening of at least 10 bp over 20 observations in the 126 sessions through each reference date. Lead is measured in calendar days, with a dash for no signal. The last column shows the worst Nasdaq close versus the anchor over the next 63 sessions, including the origin. These retrospective anchors include broad-market reference dates and need not be local Nasdaq highs.</p>{tab(e)}"""
    )
    if {"Dot-com", "GFC"} <= set(e.index):
        html += f"""<p>Widening appeared {e.at["Dot-com", "Lead days"]:.0f} days before March 2000 and {e.at["GFC", "Lead days"]:.0f} days before October 2007. Yet the net 60-session moves at those dates were {e.at["Dot-com", "60d Δ bp"]:+.0f} and {e.at["GFC", "60d Δ bp"]:+.0f} bp. An earlier alarm can fade by the peak. The lookback caps measured leads and the selected events favor finding stress.</p>"""
    html += f"""<h2>02 &nbsp; Credit and funding</h2>{tab(pd.DataFrame.from_dict(recent, orient="index", columns=["Observation", "Level", "Unit"]))}
    <p>Debt covers US nonfinancial corporate loans and debt securities. Bank C&amp;I delinquency is distinct from an issuer default rate, which is unavailable. Monthly and quarterly dates are period labels. {"Licensed quotes shown above." if len(a.filter(regex="^CD[SX]_").columns) else "No licensed CDS or CDX observations were supplied. Nothing here establishes a change in default swap pricing."}</p>
    <p>Using standardized daily changes across five ICE spreads, principal component one explains {var:.1%} of variation. Index overlap can inflate that share. This full-sample description never enters forecasts. Over the research history, daily Baa–Aaa changes correlate {lagged(f, 5).loc[1]:.3f} with next-session Nasdaq returns and {lagged(f, 5).loc[5]:.3f} with returns five sessions later. These unconditional associations offer limited timing evidence.</p>
    <h2>03 &nbsp; Technology investment and borrowing</h2>
    <p>Fiscal years, USD millions. Debt includes current maturities of long-term debt. Coverage divides operating income by interest expense. FCF deducts cash purchases of property and equipment from operating cash flow, before finance lease principal. Fiscal year ends differ.</p>{tab(z.drop(columns="source").set_index(["issuer", "year"]))}
    <p>Microsoft spent 6.3% of operating cash on capital additions in FY2000 and 63.4% in FY2026. Its long-term debt carrying amount fell from FY2024 to FY2026. Meta’s debt more than doubled during FY2025 while its cash investment rose and FCF stayed positive. The companies illustrate different financing paths during an infrastructure buildout. Their consolidated accounts do not isolate AI spending or trace borrowed funds to specific projects.</p>
    <p>Microsoft survived the earlier cycle. Comparing its changing business mix and accounting across decades cannot establish sector-wide resilience. These selected issuers are excluded from historical training.</p>"""
    if not o.empty:
        h = accuracy(o)
        html += f"""<h2>04 &nbsp; Out-of-sample evidence</h2>
        <p>From {o.index.min():%b %Y} through {o.index.max():%b %Y}, {o.Hit.sum()} of {len(o)} non-overlapping windows saw a Nasdaq close at least 8% below the origin within 21 sessions. Core above 50 flagged {h["Alerts"]:.0f} windows with <strong>{h["False positives"]:.0f} false positives</strong> and {h.Misses:.0f} misses. Precision was {h.Precision:.1%}, recall {h.Recall:.1%} and accuracy {h.Accuracy:.1%}. Always forecasting no hit achieved {1 - o.Hit.mean():.1%} accuracy.</p>
        {tab(g)}<p>Rates are fractions with illustrative 95% Wilson bounds. Sparse severe observations and serial dependence limit confidence. Fixed thresholds are descriptive. The full monitor changes coverage and lacks enough crisis history for equivalent validation.</p>
        <h3>Monitor after the first 252 HY sessions</h3>{tab(recent_bands(o))}<p>These recent observations are too few to infer stable regime rates.</p><h3>Predictive models</h3>{tab(m)}<p>Adding credit to the drawdown and VIX logistic benchmark changed AUC by {m.loc["Logit", "ROC AUC"] - m.loc["Equity + VIX", "ROC AUC"]:+.3f} and Brier score by {m.loc["Logit", "Brier"] - m.loc["Equity + VIX", "Brier"]:+.3f}. Higher ROC AUC and average precision favor ranking. Lower Brier favors probability accuracy. The logistic model {"failed to beat" if m.loc["Logit", "Brier"] >= m.loc["Baseline", "Brier"] else "beat"} the expanding historical frequency on Brier score. Treat these as exploratory correction screens.</p>
        <p>Annual expanding fits require at least 72 completed windows and five positives. Training labels end strictly before each test block. Predictors use the prior session’s quality gap, 20-observation change, 252-observation Z-score, Nasdaq drawdown and VIX. Scaling is fit inside each logistic fold. The alternative tree has depth two and minimum leaf size 25. No tuning uses test outcomes.</p>"""
    html += f"""<h2>05 &nbsp; Construction and limitations</h2>
    <p>Signals use expanding percentile ranks, except a binary divergence flag for 10 bp widening alongside nonnegative 20-session Nasdaq performance. Positive weights are normalized over available inputs. Core uses the quality gap, momentum, VIX, inverse curve and divergence. The monitor adds HY, IG, lagged EBP and NFCI, and CDX IG when eligible. Latest component readings follow.</p>
    {tab(pd.DataFrame({"Weight": CFG["weights"], "Reading": p.loc[t]}))}
    <p>Current-vintage history may contain revisions. Release buffers are approximate. Lead estimates depend on thresholds, anchor selection and missing sessions. Baa–Aaa embeds duration and liquidity differences. The comparisons cannot establish causation or forecast systemic failure.</p>
    <h2>Sources and coverage</h2><p>Local research use only. Follow each linked provider’s reuse terms. Missing counts refer to explicit blank cells.</p>"""
    for r in q.itertuples():
        html += f'<p><a href="{escape(r.link)}">{escape(r.source)}</a> · {r.series} · {r.first!s} – {r.last!s} · {r.frequency} / {r.unit} · {r.missing} missing · {r.terms}</p>'
    for url in z.source.unique():
        html += f'<p><a href="{url}">{url}</a></p>'
    Path("reports").mkdir(exist_ok=True)
    Path("reports/credit-review.html").write_text(
        re.sub(r"\bnan\b", "unavailable", html) + "</html>", encoding="utf-8"
    )
