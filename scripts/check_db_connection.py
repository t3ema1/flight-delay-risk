"""Check that SQL Server is reachable and create the FlightRisk database if it is missing.

Usage:  .venv\\Scripts\\python scripts\\check_db_connection.py
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
load_dotenv(ROOT / ".env.example")  # fallback defaults; does not override values from .env

SERVER = os.getenv("SQL_SERVER", r"localhost\SQLEXPRESS")
DATABASE = os.getenv("SQL_DATABASE", "FlightRisk")
DRIVER = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")


def connect(database: str = "master") -> pyodbc.Connection:
    conn_str = (
        f"DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={database};"
        "Trusted_Connection=yes;TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, autocommit=True, timeout=10)


def run_script(conn: pyodbc.Connection, path: Path) -> None:
    """Run a .sql file that uses GO batch separators."""
    batches = re.split(r"^\s*GO\s*$", path.read_text(encoding="utf-8"), flags=re.MULTILINE | re.IGNORECASE)
    cur = conn.cursor()
    for batch in batches:
        if batch.strip():
            cur.execute(batch)


def main() -> int:
    if DRIVER not in pyodbc.drivers():
        print(f"ODBC driver '{DRIVER}' is not installed. Installed: {pyodbc.drivers()}")
        print("Install it: see docs/setup_sql_server.md, step 2.")
        return 1
    try:
        conn = connect()
    except pyodbc.Error as exc:
        print(f"Could not connect to {SERVER}: {exc}")
        print("Is SQL Server Express installed and the 'SQL Server (SQLEXPRESS)' service running?")
        return 1

    version = conn.cursor().execute("SELECT @@VERSION").fetchone()[0].splitlines()[0]
    print(f"Connected to {SERVER}: {version}")

    run_script(conn, ROOT / "sql" / "00_create_database.sql")
    files = conn.cursor().execute(
        "SELECT name, physical_name FROM sys.master_files WHERE database_id = DB_ID(?)", DATABASE
    ).fetchall()
    print(f"Database {DATABASE} ready. Files:")
    for name, physical in files:
        print(f"  {name}: {physical}")
    if any(p.upper().startswith("C:") for _, p in files):
        print("WARNING: database files are on C:, which is low on space. Move them to D: (ask Claude).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
