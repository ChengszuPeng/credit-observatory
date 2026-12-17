import hashlib
import io
import logging
import os
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from dotenv import load_dotenv

from .fetch import IDS, RAW, URL, refresh

logger = logging.getLogger(__name__)

OUT = Path("data/processed")
NAMES = dict(
    zip(
        IDS,
        [
            "HY",
            "IG",
            "BBB",
            "BB",
            "CCC",
            "Baa",
            "Aaa",
            "Nasdaq",
            "SP500",
            "VIX",
            "UST10",
            "UST2",
            "FedFunds",
            "NFCI",
            "ANFCI",
            "Debt",
            "Delinquency",
        ],
        strict=True,
    )
)
NAMES["EBP"] = "EBP"
OAS = ["HY", "IG", "BBB", "BB", "CCC"]
SPREADS = ["Baa-Aaa", "Baa-10Y", "Curve", "EBP"] + OAS


def unit(k):
    if k in SPREADS or k.startswith(("CDS_", "CDX_")):
        return "bp"
    if k in ["Nasdaq", "SP500", "VIX", "NFCI", "ANFCI"]:
        return "index"
    return "USD mn" if k == "Debt" else "%"


def frequency(k):
    return {
        "Debt": "Q",
        "Delinquency": "Q",
        "EBP": "M",
        "NFCI": "W",
        "ANFCI": "W",
        "FedFunds": "calendar day",
    }.get(k, "D")


def rights(k):
    if k in OAS:
        return "ICE Data Indices • prior permission"
    if k in ["Baa", "Aaa", "Nasdaq", "SP500", "VIX"]:
        return {
            "Baa": "Moody’s",
            "Aaa": "Moody’s",
            "Nasdaq": "Nasdaq",
            "SP500": "S&P DJI",
            "VIX": "Cboe",
        }[k] + (
            " • pre-approval required"
            if k in ["Nasdaq", "SP500"]
            else " • copyrighted, citation required"
        )
    if k.startswith(("CDX_", "CDS_")):
        return "Private • vendor terms"
    if k in ["NFCI", "ANFCI"]:
        return "Chicago Fed • copyrighted, citation required"
    if k == "EBP":
        return "Fed Board research • cite authors, check terms"
    return "Federal Reserve • public domain, cite source"


def cds(file):
    a = pd.read_csv(file)
    if list(a) != ["date", "instrument", "bps"] or a.empty:
        raise ValueError("Expected date,instrument,bps")
    a.date = pd.to_datetime(a.date, format="%Y-%m-%d")
    a.bps = pd.to_numeric(a.bps)
    if (
        a.isna().any().any()
        or not a.instrument.astype(str)
        .str.fullmatch(r"CDX_(IG|HY)|CDS_[A-Z0-9.]{1,16}_5Y")
        .all()
        or (a.date > pd.Timestamp.today()).any()
        or not np.isfinite(a.bps).all()
        or (a.bps < 0).any()
    ):
        raise ValueError("Invalid date, symbol or spread")
    return a.pivot(index="date", columns="instrument", values="bps").sort_index()


def private_update():
    load_dotenv()
    url = os.getenv("CDS_URL")
    if not url:
        return
    if not url.startswith("https://"):
        raise ValueError("HTTPS required")
    r = requests.get(
        url,
        headers={"Authorization": "Bearer " + os.environ["CDS_TOKEN"]},
        timeout=25,
        allow_redirects=False,
    )
    r.raise_for_status()
    cds(io.BytesIO(r.content))
    (RAW / "cds.csv").write_bytes(r.content)


def quality(k, x, src, link):
    y = x.dropna()
    f = frequency(k)
    last = y.index.max()
    return {
        "series": k,
        "source": src,
        "unit": unit(k),
        "frequency": f,
        "first": y.index.min(),
        "last": last,
        "observations": len(y),
        "missing": x.isna().sum(),
        "stale": y.empty
        or (pd.Timestamp.today() - last).days > {"Q": 200, "M": 80, "W": 18}.get(f, 6),
        "terms": rights(k),
        "link": link,
    }


def build(online=False):
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    if online:
        refresh()
        try:
            private_update()
        except (
            OSError,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            requests.RequestException,
            pd.errors.ParserError,
        ):
            logger.warning("Private feed failed, retaining local file")
    data = {}
    rows = []
    for code, k in NAMES.items():
        x = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
        try:
            a = pd.read_csv(RAW / (code + ".csv"), index_col=0, na_values=["."])
            a.index = pd.to_datetime(a.index)
            v = a[code if k != "EBP" else "ebp"].astype(float).sort_index()
            if (
                v.index.has_duplicates
                or v.index.hasnans
                or v.index.max() > pd.Timestamp.today()
                or not np.isfinite(v.dropna()).all()
                or v.dropna().empty
            ):
                raise ValueError(code)
            x = v * 100 if k in SPREADS else v
        except (
            OSError,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            requests.RequestException,
            pd.errors.ParserError,
        ) as e:
            logger.warning("%s unavailable %s", code, e)
        data[k] = x
        row = quality(
            k,
            x,
            code,
            URL[code] if k == "EBP" else "https://fred.stlouisfed.org/series/" + code,
        )
        file = RAW / (code + ".csv")
        if file.exists():
            row["retrieved_utc"] = pd.Timestamp.fromtimestamp(
                file.stat().st_mtime, tz="UTC"
            )
            row["sha256"] = hashlib.sha256(file.read_bytes()).hexdigest()
        rows.append(row)
    a = pd.DataFrame(data).sort_index()
    for k, l, r in [
        ("Baa-Aaa", "Baa", "Aaa"),
        ("Baa-10Y", "Baa", "UST10"),
        ("Curve", "UST10", "UST2"),
    ]:
        a[k] = ((a[l] - a[r]) * 100).round(6)
    if (RAW / "cds.csv").exists():
        d = cds(RAW / "cds.csv")
        a = a.join(d, how="outer")
        rows.extend(quality(k, d[k], "Licensee", "") for k in d)
    a.index.name = "date"
    q = pd.DataFrame(rows)
    if a.dropna(how="all").empty:
        raise RuntimeError("No observations. Check connectivity or restore cache.")
    with sqlite3.connect(OUT / "market.db") as db:
        a.to_sql("market", db, if_exists="replace")
        q.to_sql("catalog", db, index=False, if_exists="replace")
    for name, df in [("market", a), ("catalog", q)]:
        tmp = OUT / (name + ".tmp")
        df.to_parquet(tmp)
        tmp.replace(OUT / (name + ".parquet"))
    return a, q


def load():
    return tuple(pd.read_parquet(OUT / (s + ".parquet")) for s in ("market", "catalog"))


def tech():
    a = pd.read_csv("data/filings.csv")
    a["FCF"] = a.CFO - a.Capex
    a["Coverage x"] = a["Operating income"] / a.Interest
    a["Capex / CFO %"] = 100 * a.Capex / a.CFO
    return a.sort_values(["issuer", "year"]).round(2)
