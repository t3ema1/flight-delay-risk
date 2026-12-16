"""The whole monthly job in one command: look for a new month, load it, check it, write the risk report.

Usage:  python -m src.pipeline.run_monthly

Safe to run as often as you like (Windows Task Scheduler runs it every week):
- Nothing new: it says so and stops.
- Several months behind: it loads them one by one, oldest first.
- A serious data check fails: the month is rolled back, no report is written, and the next run downloads the file again.
- The report failed after a good load: the next run writes the missing report.
- The BTS site doesn't answer: it stops with a clear message. If you saved the month yourself as
  data/raw/bts/bts_mkt_YYYY_MM.zip, it loads that file instead.

It never changes a price. Every run is written to logs/run_monthly.log. Exit code 0 = fine, 1 = needs attention.
"""
from __future__ import annotations

import logging
import sys
import time
import zipfile
from collections.abc import Callable
from logging.handlers import RotatingFileHandler

import pandas as pd
import pyodbc

from src.analysis.data import CACHE_DIR
from src.pipeline.db import ROOT, connect
from src.pipeline.download import SiteUnavailable, download_month, is_published, local_path
from src.pipeline.load_month import load_month
from src.pipeline.monthly_report import OUT_DIR, write_report

log = logging.getLogger(__name__)
LOG_FILE = ROOT / "logs" / "run_monthly.log"
TRIES, WAIT_SECONDS = 3, 60


class NeedsAttention(RuntimeError):
    """The run stopped for a reason a person should read. The message says what to do."""


def latest_loaded_month(conn: pyodbc.Connection) -> str:
    month = conn.cursor().execute("SELECT MAX(load_month) FROM mart.flight_summary").fetchone()[0]
    if month is None:
        raise NeedsAttention("The database is empty. Load the first months with scripts/backfill_load.py.")
    return month


def open_database() -> pyodbc.Connection:
    try:
        conn = connect()
    except pyodbc.Error as exc:
        raise NeedsAttention("SQL Server can't be reached. Start the service 'SQL Server (SQLEXPRESS)' and run this "
                             "again.") from exc
    # held until close_database, so two runs can never load at the same time
    got_lock = conn.cursor().execute("DECLARE @r int; EXEC @r = sp_getapplock @Resource = 'run_monthly', "
                                     "@LockMode = 'Exclusive', @LockOwner = 'Session', @LockTimeout = 0; "
                                     "SELECT @r;").fetchone()[0]
    if got_lock < 0:
        conn.close()
        raise NeedsAttention("Another monthly run is still working. Nothing was done.")
    return conn


def close_database(conn: pyodbc.Connection) -> None:
    # release by hand: closing only returns the connection to ODBC's pool, which would keep the lock
    conn.cursor().execute("EXEC sp_releaseapplock @Resource = 'run_monthly', @LockOwner = 'Session'")
    conn.close()


def with_retries(action: Callable[[], object], what: str) -> object:
    for attempt in range(1, TRIES + 1):
        try:
            return action()
        except (SiteUnavailable, OSError, ValueError) as exc:      # requests' errors are OSErrors; ValueError = broken ZIP
            if attempt == TRIES:
                raise
            log.info("%s failed (%s). Trying again in %d seconds.", what, exc, WAIT_SECONDS)
            time.sleep(WAIT_SECONDS)
    raise AssertionError("unreachable")


def get_file(month: str) -> bool:
    """Make sure the month's ZIP is on disk. False = not published yet."""
    year, number = int(month[:4]), int(month[5:])
    path = local_path(year, number)
    try:
        if not with_retries(lambda: is_published(year, number), "Checking the BTS site"):
            return False
        # force: a file left over from a failed run may be the broken one
        with_retries(lambda: download_month(year, number, force=True), f"Downloading {month}")
        return True
    except (SiteUnavailable, OSError, ValueError) as exc:
        if path.exists() and zipfile.is_zipfile(path):
            log.info("The BTS site can't be used (%s), but %s is on this PC, so that file is used.", exc, path.name)
            return True
        raise NeedsAttention(f"Couldn't check or download {month}: {exc}. The next run tries again. You can also download "
                             f"the month in a browser and save it as {path.relative_to(ROOT)}.") from exc


def has_report(month: str) -> bool:
    return (OUT_DIR / f"risk_report_{month}.pdf").exists()


def make_report(month: str) -> None:
    try:
        write_report(month)
    except Exception as exc:
        raise NeedsAttention(f"{month} is loaded, but its report failed: {exc}. The next run tries again.") from exc


def run() -> list[str]:
    """Do everything that is due. Returns the months that were loaded."""
    loaded: list[str] = []
    conn = open_database()
    try:
        latest = latest_loaded_month(conn)
        log.info("Latest month in the database: %s", latest)
        if not has_report(latest):
            log.info("%s has no report yet, so it is written now.", latest)
            make_report(latest)
        while True:
            month = str(pd.Period(latest, "M") + 1)
            if pd.Period(month, "M") >= pd.Timestamp.now().to_period("M"):
                break                                              # a month that isn't over can't be published
            try:
                published = get_file(month)
            except NeedsAttention as exc:
                if not loaded:
                    raise
                log.warning("%s", exc)                             # this run already did its job: look again next time
                break
            if not published:
                log.info("%s is not published yet.", month)
                break
            try:
                load_month(month)
            except Exception as exc:
                raise NeedsAttention(f"{month} was not loaded: {exc}. The database still ends at {latest}, and no report "
                                     "was written.") from exc
            for old in CACHE_DIR.glob("*.parquet"):                # saved query results don't know the new month
                old.unlink()
            loaded.append(month)
            make_report(month)
            latest = month
    finally:
        close_database(conn)
    return loaded


def main() -> int:
    LOG_FILE.parent.mkdir(exist_ok=True)
    handlers: list[logging.Handler] = [RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=2, encoding="utf-8")]
    if sys.stderr is not None:                                     # the scheduled run has no window to write to
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=handlers)
    logging.captureWarnings(True)
    log.info("=== Monthly run started")
    try:
        loaded = run()
    except NeedsAttention as exc:
        log.error("=== NEEDS ATTENTION: %s", exc)
        return 1
    except Exception:
        log.exception("=== NEEDS ATTENTION: unexpected error")
        return 1
    if loaded:
        log.info("=== DONE: loaded %s. Read the report in reports/monthly, then click Refresh in Power BI.", ", ".join(loaded))
    else:
        log.info("=== DONE: nothing new.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
