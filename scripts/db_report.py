"""Print a quick health report of the database: load log, data-quality results, row counts, KPIs.

Usage:  .venv\\Scripts\\python scripts\\db_report.py [YYYY-MM]
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.pipeline.db import connect  # noqa: E402

warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option("display.width", 200, "display.max_columns", 20, "display.max_rows", 100)


def q(conn, sql: str, *params) -> pd.DataFrame:
    return pd.read_sql(sql, conn, params=list(params) or None)


def main(month: str | None) -> None:
    with connect() as conn:
        print("== Latest load per month ==")
        print(q(conn, """
            SELECT l.load_month, l.status, l.rows_loaded, l.message
            FROM ops.load_log l
            WHERE l.run_id = (SELECT MAX(run_id) FROM ops.load_log x WHERE x.load_month = l.load_month)
            ORDER BY l.load_month""").to_string(index=False))

        print("\n== Data-quality results (latest run" + (f", {month}" if month else "s, failures only") + ") ==")
        dq = q(conn, """
            SELECT d.load_month, d.test_name, d.severity, d.failed_rows, d.passed, d.details
            FROM ops.dq_results d
            WHERE d.run_id = (SELECT MAX(run_id) FROM ops.dq_results x WHERE x.load_month = d.load_month)
            ORDER BY d.load_month, d.test_name""")
        print((dq[dq.load_month == month] if month else dq[~dq.passed.astype(bool)]).to_string(index=False)
              or "all passed")

        print("\n== Table sizes ==")
        print(q(conn, """
            -- rows and pages summed separately: a columnstore partition has several allocation units
            SELECT s.name + '.' + t.name AS table_name,
                   (SELECT SUM(p.rows) FROM sys.partitions p
                    WHERE p.object_id = t.object_id AND p.index_id IN (0, 1)) AS row_count,
                   (SELECT CAST(SUM(a.used_pages) * 8 / 1024.0 AS decimal(10,1))
                    FROM sys.partitions p JOIN sys.allocation_units a ON a.container_id = p.partition_id
                    WHERE p.object_id = t.object_id AND p.index_id IN (0, 1)) AS used_mb
            FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id
            WHERE s.name IN ('stg', 'core', 'ops')
            ORDER BY s.name, t.name""").to_string(index=False))

        if month:
            print(f"\n== KPIs by brand, {month} ==")
            print(q(conn, "SELECT * FROM mart.v_monthly_kpis_by_brand WHERE year_month = ? ORDER BY flights DESC",
                    month).to_string(index=False))
            print(q(conn, """
                SELECT COUNT_BIG(*) AS flights,
                       CAST(100.0 * SUM(CAST(is_on_time AS int)) / SUM(CASE WHEN flight_status='completed' THEN 1 ELSE 0 END) AS decimal(5,2)) AS on_time_pct,
                       CAST(100.0 * AVG(CAST(is_claim AS float)) AS decimal(5,2)) AS claim_pct,
                       SUM(CAST(returned_to_origin AS int)) AS returned_to_origin,
                       SUM(CASE WHEN actual_dep_local >= DATEADD(day, 1, CAST(flight_date AS datetime2)) THEN 1 ELSE 0 END) AS departed_next_day
                FROM core.fact_flights WHERE load_month = ?""", month).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
