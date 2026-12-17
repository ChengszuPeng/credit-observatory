import io
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

logger = logging.getLogger(__name__)

RAW = Path("data/raw")
IDS = [
    "BAMLH0A0HYM2",
    "BAMLC0A0CM",
    "BAMLC0A4CBBB",
    "BAMLH0A1HYBB",
    "BAMLH0A3HYC",
    "DBAA",
    "DAAA",
    "NASDAQCOM",
    "SP500",
    "VIXCLS",
    "DGS10",
    "DGS2",
    "DFF",
    "NFCI",
    "ANFCI",
    "BCNSDODNS",
    "DRBLACBS",
]
URL = {k: "https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + k for k in IDS}
URL["EBP"] = "https://www.federalreserve.gov/econres/notes/feds-notes/ebp_csv.csv"


def download(k):
    file = RAW / (k + ".csv")
    if file.exists() and time.time() - file.stat().st_mtime < 3600:
        return
    for i in range(3):
        try:
            r = requests.get(URL[k], timeout=40)
            r.raise_for_status()
            if k.lower() not in r.text.splitlines()[0].lower() or len(r.content) < 500:
                raise ValueError(r.text[:90])
            frame = pd.read_csv(io.BytesIO(r.content), na_values=["."])
            dates = pd.to_datetime(frame.iloc[:, 0])
            values = pd.to_numeric(frame[k if k != "EBP" else "ebp"])
            if (
                dates.hasnans
                or dates.duplicated().any()
                or dates.max() > pd.Timestamp.today()
                or values.dropna().empty
                or values.abs().max() == float("inf")
            ):
                raise ValueError("Invalid observations")
            if (
                file.exists()
                and dates.max() < pd.to_datetime(pd.read_csv(file).iloc[:, 0]).max()
            ):
                raise ValueError("Regressing feed date")
            tmp = file.with_suffix(".part")
            tmp.write_bytes(r.content)
            tmp.replace(file)
            logger.info("%s %s", k, len(r.content))
            return
        except (
            OSError,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            requests.RequestException,
            pd.errors.ParserError,
        ) as e:
            logger.warning("%s %s", k, e)
            time.sleep(2**i)


def refresh():
    RAW.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(download, URL))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    refresh()
