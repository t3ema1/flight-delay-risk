"""Run the data-quality tests in sql/tests/ for one load month.

Each test file is a single SELECT that returns one row:
    test_name, severity ('error' blocks the load, 'warn' is reported), failed_rows, details
The variable @load_month (char(7), 'YYYY-MM') is declared by this runner.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

TESTS_DIR = Path(__file__).resolve().parents[2] / "sql" / "tests"


def run_tests(cursor, load_month: str) -> pd.DataFrame:
    rows = []
    for path in sorted(TESTS_DIR.glob("*.sql")):
        sql = "DECLARE @load_month char(7) = ?;\n" + path.read_text(encoding="utf-8-sig")
        test_name, severity, failed_rows, details = cursor.execute(sql, load_month).fetchone()
        rows.append({"test_name": test_name, "severity": severity, "failed_rows": int(failed_rows),
                     "passed": int(failed_rows) == 0, "details": details, "file": path.name})
    return pd.DataFrame(rows)
