"""Load one BTS month into SQL Server: file -> stg -> core, gated by data-quality tests.

Usage:
    python -m src.pipeline.load_month 2026-09
Steps:
    1. download the ZIP if missing
    2. read the needed columns and validate the file (columns present, dates inside the month)
    3. replace stg.flights and the reference tables
    4. in ONE transaction: core.usp_load_month + data-quality tests + Power BI summary for the month
       -> commit, or roll back on any error
    5. record the run in ops.load_log and ops.dq_results
"""
from __future__ import annotations

import argparse
import logging
import time
from pathlib import Path

import airportsdata
import pandas as pd

from src.analysis.profiling import read_bts_zip
from src.pipeline import db
from src.pipeline.download import download_month
from src.pipeline.months import parse_month
from src.pipeline.quality import run_tests

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
CARRIER_REF = ROOT / "data" / "reference" / "carriers.csv"

# Columns copied to stg.flights, in table order.
STG_COLUMNS = [
    "FlightDate", "IATA_Code_Marketing_Airline", "DOT_ID_Marketing_Airline", "Flight_Number_Marketing_Airline",
    "IATA_Code_Operating_Airline", "DOT_ID_Operating_Airline", "Flight_Number_Operating_Airline", "Tail_Number",
    "OriginAirportID", "Origin", "OriginCityMarketID", "OriginCityName", "OriginState", "OriginStateName",
    "DestAirportID", "Dest", "DestCityMarketID", "DestCityName", "DestState", "DestStateName",
    "CRSDepTime", "DepTime", "DepDelay", "DepDel15", "DepTimeBlk", "TaxiOut", "WheelsOff", "WheelsOn", "TaxiIn",
    "CRSArrTime", "ArrTime", "ArrDelay", "ArrDel15", "ArrTimeBlk",
    "Cancelled", "CancellationCode", "Diverted", "CRSElapsedTime", "ActualElapsedTime", "AirTime", "Distance",
    "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay",
    "DivAirportLandings", "DivReachedDest", "DivArrDelay", "Div1Airport", "Duplicate",
]
TEXT_COLUMNS = {
    "IATA_Code_Marketing_Airline", "IATA_Code_Operating_Airline", "Tail_Number", "Origin", "OriginCityName",
    "OriginState", "OriginStateName", "Dest", "DestCityName", "DestState", "DestStateName", "DepTimeBlk",
    "ArrTimeBlk", "CancellationCode", "Div1Airport", "Duplicate",
}
PROCESSED_DIR = ROOT / "data" / "processed"


class LoadError(RuntimeError):
    """Raised when a file fails validation or a blocking data-quality test fails."""


def read_and_validate(path: Path, year: int, month: int) -> pd.DataFrame:
    with_all = read_bts_zip(path, usecols=lambda c: c in set(STG_COLUMNS))
    missing = [c for c in STG_COLUMNS if c not in with_all.columns]
    if missing:
        raise LoadError(f"{path.name}: expected columns missing (BTS schema change?): {missing}")
    df = with_all[STG_COLUMNS].copy()

    dates = pd.to_datetime(df["FlightDate"], format="%Y-%m-%d")
    outside = ~((dates.dt.year == year) & (dates.dt.month == month))
    if outside.any():
        raise LoadError(f"{path.name}: {outside.sum()} rows have a FlightDate outside {year}-{month:02d}")
    if len(df) == 0:
        raise LoadError(f"{path.name}: file has no rows")
    df["FlightDate"] = dates.dt.date
    return df


def load_staging(conn, df: pd.DataFrame, load_month_text: str) -> None:
    """Replace stg.flights with this month via BULK INSERT from a temporary CSV.

    BULK INSERT is ~20x faster than row-by-row inserts from Python (seconds instead of minutes per month).
    The SQL Server service reads the file itself, so the path must be on this machine.
    """
    out = df.copy()
    for col in out.columns:
        if col not in TEXT_COLUMNS and col != "FlightDate":
            out[col] = out[col].astype("Int64")  # 1632.0 -> 1632, NaN -> empty field
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = PROCESSED_DIR / f"stg_flights_{load_month_text}.csv"
    out.to_csv(csv_path, index=False, na_rep="", date_format="%Y-%m-%d", encoding="utf-8")
    try:
        cur = conn.cursor()
        cur.execute("TRUNCATE TABLE stg.flights")
        cur.execute(
            f"BULK INSERT stg.flights FROM '{csv_path}' "
            "WITH (FORMAT = 'CSV', FIRSTROW = 2, KEEPNULLS, TABLOCK, CODEPAGE = '65001')")
        staged = cur.execute("SELECT COUNT_BIG(*) FROM stg.flights").fetchone()[0]
        if staged != len(df):
            raise LoadError(f"BULK INSERT staged {staged:,} rows, expected {len(df):,}")
    finally:
        csv_path.unlink(missing_ok=True)


def load_reference(conn, df: pd.DataFrame) -> None:
    cur = conn.cursor()
    carriers = pd.read_csv(CARRIER_REF, dtype=str)
    cur.execute("TRUNCATE TABLE stg.carrier_ref")
    cur.executemany("INSERT INTO stg.carrier_ref (iata_code, carrier_name, carrier_type) VALUES (?, ?, ?)",
                    list(carriers.itertuples(index=False, name=None)))

    known = airportsdata.load("IATA")
    codes = sorted(set(df["Origin"]) | set(df["Dest"]))
    rows = [(c, known[c]["name"], round(known[c]["lat"], 6), round(known[c]["lon"], 6), known[c]["tz"])
            if c in known else (c, None, None, None, None) for c in codes]
    cur.execute("TRUNCATE TABLE stg.airport_ref")
    cur.executemany("INSERT INTO stg.airport_ref (iata_code, airport_name, latitude, longitude, time_zone) "
                    "VALUES (?, ?, ?, ?, ?)", rows)


def load_month(load_month_text: str) -> int:
    """Load one month. Returns the number of rows loaded into core.fact_flights."""
    year, month = parse_month(load_month_text)
    load_month_text = f"{year}-{month:02d}"
    started = time.perf_counter()

    log_conn = db.connect()  # autocommit connection for the run log, survives rollbacks
    run_id = log_conn.cursor().execute(
        "INSERT INTO ops.load_log (load_month, status) OUTPUT inserted.run_id VALUES (?, 'running')",
        load_month_text).fetchone()[0]

    def finish(status: str, message: str, file_rows: int | None = None, loaded: int | None = None) -> None:
        log_conn.cursor().execute(
            "UPDATE ops.load_log SET status = ?, message = ?, rows_in_file = ?, rows_loaded = ?, "
            "finished_at = SYSDATETIME() WHERE run_id = ?", status, message[:2000], file_rows, loaded, run_id)

    file_rows = None
    try:
        path = download_month(year, month)
        log_conn.cursor().execute("UPDATE ops.load_log SET source_file = ? WHERE run_id = ?", path.name, run_id)
        df = read_and_validate(path, year, month)
        file_rows = len(df)
        log.info("%s: %s rows read and validated", load_month_text, f"{file_rows:,}")

        with db.connect() as conn:
            load_staging(conn, df, load_month_text)
            load_reference(conn, df)
        log.info("%s: staging loaded (%.0fs)", load_month_text, time.perf_counter() - started)

        work = db.connect(autocommit=False)
        try:
            cur = work.cursor()
            cur.execute("EXEC core.usp_load_month @load_month = ?", load_month_text)
            results = run_tests(cur, load_month_text)
            errors = results[(results["severity"] == "error") & (~results["passed"])]
            if not errors.empty:
                work.rollback()
                raise LoadError("Blocking data-quality tests failed: " + "; ".join(
                    f"{r.test_name} ({r.failed_rows} rows: {r.details})" for r in errors.itertuples()))
            loaded = cur.execute("SELECT COUNT_BIG(*) FROM core.fact_flights WHERE load_month = ?",
                                 load_month_text).fetchone()[0]
            # same transaction: the Power BI summary can never disagree with the flights
            cur.execute("SET NOCOUNT ON; EXEC mart.usp_refresh_flight_summary @load_month = ?", load_month_text)
            work.commit()
        except Exception:
            work.rollback()
            raise
        finally:
            _save_dq_results(log_conn, run_id, load_month_text, locals().get("results"))
            work.close()

        warnings = results[(results["severity"] == "warn") & (~results["passed"])]
        msg = f"{loaded:,} rows in {time.perf_counter() - started:.0f}s"
        if not warnings.empty:
            msg += " | warnings: " + ", ".join(warnings["test_name"])
        finish("succeeded", msg, file_rows, int(loaded))
        log.info("%s: succeeded, %s", load_month_text, msg)
        return int(loaded)
    except Exception as exc:
        finish("failed", f"{type(exc).__name__}: {exc}", file_rows)
        log.error("%s: FAILED %s", load_month_text, exc)
        raise
    finally:
        log_conn.close()


def _save_dq_results(conn, run_id: int, load_month_text: str, results: pd.DataFrame | None) -> None:
    if results is None or results.empty:
        return
    conn.cursor().executemany(
        "INSERT INTO ops.dq_results (run_id, load_month, test_name, severity, failed_rows, passed, details) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(run_id, load_month_text, r.test_name, r.severity, int(r.failed_rows), bool(r.passed),
          None if pd.isna(r.details) else str(r.details)[:500])
         for r in results.itertuples()])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("month", help="YYYY-MM")
    load_month(parser.parse_args().month)
