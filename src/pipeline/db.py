"""Database connection and SQL-script helpers."""
from __future__ import annotations

import os
import re
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

SQL_DIR = ROOT / "sql"
# Order in which schema scripts are applied by setup_database().
SCHEMA_SCRIPTS = [
    "00_create_database.sql",
    "ops/01_ops_tables.sql",
    "staging/01_stg_tables.sql",
    "core/01_dimensions.sql",
    "core/02_fact_flights.sql",
    "core/03_usp_load_month.sql",
    "marts/01_mart_views.sql",
    "marts/02_flights_enriched.sql",
    "marts/03_price_tiers.sql",
    "marts/04_flight_summary.sql",
    "marts/05_powerbi_views.sql",
]


def connect(database: str | None = None, autocommit: bool = True) -> pyodbc.Connection:
    server = os.getenv("SQL_SERVER", r"localhost\SQLEXPRESS")
    database = database or os.getenv("SQL_DATABASE", "FlightRisk")
    driver = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")
    conn_str = (
        f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};"
        "Trusted_Connection=yes;TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, autocommit=autocommit, timeout=30)


def split_batches(sql_text: str) -> list[str]:
    """Split a script on GO lines (like SSMS / sqlcmd do)."""
    parts = re.split(r"^\s*GO\s*$", sql_text, flags=re.MULTILINE | re.IGNORECASE)
    return [p for p in parts if p.strip()]


def run_script(conn: pyodbc.Connection, path: Path) -> None:
    cur = conn.cursor()
    for batch in split_batches(path.read_text(encoding="utf-8-sig")):
        cur.execute(batch)
        while cur.nextset():  # drain all result sets so errors surface
            pass


def setup_database() -> None:
    """Create or update every database object. Safe to re-run."""
    with connect("master") as conn:
        run_script(conn, SQL_DIR / SCHEMA_SCRIPTS[0])
    with connect() as conn:
        for rel in SCHEMA_SCRIPTS[1:]:
            path = SQL_DIR / rel
            if path.exists():
                run_script(conn, path)
