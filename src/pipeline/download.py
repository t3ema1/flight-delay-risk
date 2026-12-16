"""Download monthly BTS Marketing Carrier On-Time Performance ZIP files.

The Marketing Carrier file has every flight with both the brand on the ticket (marketing carrier)
and the airline that operates it (operating carrier).

Usage:
    python -m src.pipeline.download 2026-09          # one month
    python -m src.pipeline.download --check 2026-10  # only check if published
"""
from __future__ import annotations

import argparse
import logging
import zipfile
from pathlib import Path

import requests

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw" / "bts"
URL_TEMPLATE = (
    "https://transtats.bts.gov/PREZIP/"
    "On_Time_Marketing_Carrier_On_Time_Performance_Beginning_January_2018_{year}_{month}.zip"
)
TIMEOUT = 60


class SiteUnavailable(RuntimeError):
    """The BTS site did not give a usable answer, so we don't know whether the month is published."""


def month_url(year: int, month: int) -> str:
    return URL_TEMPLATE.format(year=year, month=month)  # month has no leading zero


def local_path(year: int, month: int) -> Path:
    return RAW_DIR / f"bts_mkt_{year}_{month:02d}.zip"


def is_published(year: int, month: int) -> bool:
    """True if BTS has published this month (HEAD request, nothing downloaded).

    "Not published" and "the site is down" must not look the same, so anything except a clear yes or no is an error.
    """
    try:
        resp = requests.head(month_url(year, month), timeout=TIMEOUT, allow_redirects=True)
    except requests.RequestException as exc:
        raise SiteUnavailable(f"the BTS site did not answer ({type(exc).__name__})") from exc
    if resp.status_code == 404:
        return False
    if resp.status_code != 200:
        raise SiteUnavailable(f"the BTS site answered with code {resp.status_code}")
    return "html" not in resp.headers.get("Content-Type", "").lower()      # a web page instead of a ZIP = not there


def download_month(year: int, month: int, force: bool = False) -> Path:
    """Download one month's ZIP to data/raw/bts and return its path. Skips if already present and valid."""
    target = local_path(year, month)
    if target.exists() and not force and zipfile.is_zipfile(target):
        log.info("Already downloaded: %s", target.name)
        return target

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".part")
    url = month_url(year, month)
    log.info("Downloading %s", url)
    with requests.get(url, stream=True, timeout=TIMEOUT) as resp:
        resp.raise_for_status()
        with open(tmp, "wb") as fh:
            for chunk in resp.iter_content(chunk_size=1 << 20):
                fh.write(chunk)

    if not zipfile.is_zipfile(tmp):
        tmp.unlink(missing_ok=True)
        raise ValueError(f"Downloaded file for {year}-{month:02d} is not a valid ZIP")
    tmp.replace(target)  # rename only after a complete, valid download
    log.info("Saved %s (%.1f MB)", target.name, target.stat().st_size / 1e6)
    return target


def _parse_month(text: str) -> tuple[int, int]:
    year, month = text.split("-")
    return int(year), int(month)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("month", help="YYYY-MM")
    parser.add_argument("--check", action="store_true", help="only check whether the month is published")
    parser.add_argument("--force", action="store_true", help="re-download even if the file exists")
    args = parser.parse_args()
    y, m = _parse_month(args.month)
    if args.check:
        print(f"{args.month} published: {is_published(y, m)}")
    else:
        download_month(y, m, force=args.force)
