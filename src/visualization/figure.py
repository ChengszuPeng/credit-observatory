"""A self-contained vector exhibit for offline reports."""

import math

from src.analytics.risk import PERIODS


def comparison(f):
    svg = [
        '<svg role="img" aria-label="Monthly median Baa minus Aaa spread by cycle in basis points" viewBox="0 0 850 288" style="width:100%;font:14px system-ui">'
    ]
    colors = ["#007968", "#ca613c", "#425abc"]
    for bp in range(0, 401, 100):
        y = 245 - bp / 2
        svg.append(
            f'<text x="0" y="{y + 4}">{bp}</text><path d="M40 {y}H830" stroke="#d4e1e7"/>'
        )
    for i, (label, (lo, hi)) in enumerate(PERIODS.items()):
        x = f.Spread.loc[lo:hi].resample("ME").median()
        points = " ".join(
            f"{40 + j * 11},{245 - value / 2}"
            for j, value in enumerate(x.iloc[:72])
            if math.isfinite(value)
        )
        svg.append(
            f'<text x="{50 + i * 220}" y="21" fill="{colors[i]}">● {label} · {lo} onward</text><polyline stroke="{colors[i]}" stroke-width="3" fill="none" points="{points}"/>'
        )
    svg.append(
        '<text x="40" y="274">Month 1</text><text x="700" y="274">Month 72</text></svg>'
    )
    return "".join(svg)
