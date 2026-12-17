"""Refresh the local research snapshot once or at a regular interval."""

import argparse
import logging
import time

from src.data.store import build
from src.report import publish

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline", action="store_true", help="Rebuild from local files only"
    )
    parser.add_argument(
        "--every-hours", type=int, help="Keep running and refresh every N hours"
    )
    args = parser.parse_args()
    if args.every_hours is not None and args.every_hours < 1:
        parser.error("Interval must be at least one hour")
    logging.basicConfig(
        level=logging.INFO,
        handlers=[logging.StreamHandler(), logging.FileHandler("pipeline.log")],
        format="%(asctime)s %(levelname)s %(message)s",
    )
    while True:
        try:
            a, q = build(not args.offline)
            publish(a, q)
            logger.info(
                "Built %d series. Stale or unavailable: %s",
                len(q),
                q.loc[q.stale, "series"].tolist(),
            )
        except Exception:
            if not args.every_hours:
                raise
            logger.exception("Refresh failed")
        if not args.every_hours:
            return
        time.sleep(args.every_hours * 3600)


if __name__ == "__main__":
    main()
