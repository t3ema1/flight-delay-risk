"""Download every month in a range (skips months already downloaded).

Usage:  .venv\\Scripts\\python scripts\\backfill_download.py 2023-01 2026-09
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.pipeline.download import download_month  # noqa: E402
from src.pipeline.months import month_range  # noqa: E402


def main(start: str, end: str) -> int:
    failed = []
    for year, month in month_range(start, end):
        try:
            download_month(year, month)
        except Exception as exc:  # keep going; report at the end
            logging.error("Failed %d-%02d: %s", year, month, exc)
            failed.append(f"{year}-{month:02d}")
    logging.info("Done. Failed months: %s", failed or "none")
    return 1 if failed else 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    sys.exit(main(sys.argv[1], sys.argv[2]))
