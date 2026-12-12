"""Data access for the analysis: run an aggregate query once, cache it as Parquet.

Analysis code never pulls 28M raw rows into pandas. SQL Server does the GROUP BY on the columnstore,
and Python receives the small aggregated result.
"""
from __future__ import annotations

import hashlib
import warnings
from pathlib import Path

import pandas as pd

from src.pipeline.db import connect

CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "processed" / "analysis_cache"
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")

# Shared measure list: every aggregate query exposes the same counts, so rates are computed consistently.
MEASURES = """
    COUNT_BIG(*)                                                      AS flights,
    SUM(CASE WHEN flight_status = 'completed' THEN 1 ELSE 0 END)      AS completed,
    SUM(CAST(is_on_time AS int))                                      AS on_time,
    SUM(CAST(is_cancelled AS int))                                    AS cancelled,
    SUM(CAST(is_diverted AS int))                                     AS diverted,
    SUM(CASE WHEN arr_delay_min >= 180 THEN 1 ELSE 0 END)             AS late_3h,
    SUM(CAST(is_claim AS int))                                        AS claims,
    SUM(CAST(ISNULL(carrier_delay_min, 0) AS bigint))                 AS carrier_min,
    SUM(CAST(ISNULL(weather_delay_min, 0) AS bigint))                 AS weather_min,
    SUM(CAST(ISNULL(nas_delay_min, 0) AS bigint))                     AS nas_min,
    SUM(CAST(ISNULL(security_delay_min, 0) AS bigint))                AS security_min,
    SUM(CAST(ISNULL(late_aircraft_delay_min, 0) AS bigint))           AS late_aircraft_min
"""


def query(sql: str, refresh: bool = False) -> pd.DataFrame:
    """Run SQL against FlightRisk and cache the result (keyed by the SQL text)."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{hashlib.sha1(sql.encode()).hexdigest()[:16]}.parquet"
    if path.exists() and not refresh:
        return pd.read_parquet(path)
    with connect() as conn:
        df = pd.read_sql(sql, conn)
    df.to_parquet(path, index=False)
    return df


def aggregate(group_by: list[str], where: str = "1 = 1", refresh: bool = False) -> pd.DataFrame:
    """Standard measures from mart.v_flights_enriched grouped by the given columns."""
    cols = ", ".join(group_by)
    sql = f"SELECT {cols}, {MEASURES} FROM mart.v_flights_enriched WHERE {where} GROUP BY {cols}"
    return add_rates(query(sql, refresh))


def add_rates(df: pd.DataFrame) -> pd.DataFrame:
    """Rates in % (on-time over completed flights, everything else over all scheduled flights)."""
    out = df.copy()
    out["on_time_pct"] = 100 * out["on_time"] / out["completed"].where(out["completed"] > 0)
    for col in ["cancelled", "diverted", "late_3h", "claims"]:
        out[f"{col}_pct"] = 100 * out[col] / out["flights"]
    out = out.rename(columns={"claims_pct": "claim_pct"})
    return out
