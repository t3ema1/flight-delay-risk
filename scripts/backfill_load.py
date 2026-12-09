"""Load every month in a range into SQL Server. Skips months already loaded successfully unless --force.

Usage:  .venv\\Scripts\\python scripts\\backfill_load.py 2023-01 2026-09 [--force]
"""
from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.pipeline.db import connect  # noqa: E402
from src.pipeline.load_month import load_month  # noqa: E402
from src.pipeline.months import month_range  # noqa: E402

log = logging.getLogger("backfill")


def already_loaded() -> set[str]:
    with connect() as conn:
        rows = conn.cursor().execute("""
            SELECT l.load_month FROM ops.load_log l
            WHERE l.run_id = (SELECT MAX(run_id) FROM ops.load_log x WHERE x.load_month = l.load_month)
              AND l.status = 'succeeded'""").fetchall()
    return {r[0] for r in rows}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("start")
    parser.add_argument("end")
    parser.add_argument("--force", action="store_true", help="reload months that already succeeded")
    args = parser.parse_args()

    done = set() if args.force else already_loaded()
    failed, started = [], time.perf_counter()
    for year, month in month_range(args.start, args.end):
        m = f"{year}-{month:02d}"
        if m in done:
            log.info("%s: already loaded, skipping", m)
            continue
        try:
            load_month(m)
        except Exception:  # load_month already logged it; continue with the next month
            failed.append(m)
    log.info("Backfill finished in %.1f min. Failed: %s", (time.perf_counter() - started) / 60, failed or "none")

    with connect() as conn:  # compact the columnstore (removes rows marked deleted by reloads)
        conn.cursor().execute("ALTER INDEX cci_fact_flights ON core.fact_flights REORGANIZE "
                              "WITH (COMPRESS_ALL_ROW_GROUPS = ON)")
    return 1 if failed else 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    sys.exit(main())
