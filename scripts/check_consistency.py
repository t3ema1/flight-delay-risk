"""Cross-month consistency checks on the loaded data (run after the backfill).

Usage:  .venv\\Scripts\\python scripts\\check_consistency.py
Writes docs/discovery/consistency_report.md
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.analysis.profiling import read_bts_zip  # noqa: E402
from src.pipeline.db import connect  # noqa: E402

warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
OUT = ROOT / "docs" / "discovery" / "consistency_report.md"


def airport_codes_over_time() -> pd.DataFrame:
    """AirportID <-> IATA code pairs per month, read straight from the raw files (only 4 columns)."""
    frames = []
    for path in sorted((ROOT / "data" / "raw" / "bts").glob("bts_mkt_*.zip")):
        month = path.stem[-7:].replace("_", "-")
        df = read_bts_zip(path, usecols=["OriginAirportID", "Origin", "DestAirportID", "Dest"])
        pairs = pd.concat([df[["OriginAirportID", "Origin"]].set_axis(["airport_id", "code"], axis=1),
                           df[["DestAirportID", "Dest"]].set_axis(["airport_id", "code"], axis=1)]).drop_duplicates()
        frames.append(pairs.assign(month=month))
    return pd.concat(frames)


def main() -> None:
    lines = ["# Cross-month consistency report", ""]
    with connect() as conn:
        monthly = pd.read_sql("""
            SELECT load_month, COUNT_BIG(*) AS flights,
                   CAST(100.0 * AVG(CAST(is_claim AS float)) AS decimal(5,2)) AS claim_pct,
                   CAST(100.0 * SUM(CAST(is_on_time AS int)) / SUM(CASE WHEN flight_status = 'completed' THEN 1 ELSE 0 END)
                        AS decimal(5,2)) AS on_time_pct,
                   CAST(100.0 * AVG(CAST(is_cancelled AS float)) AS decimal(5,2)) AS cancelled_pct
            FROM core.fact_flights GROUP BY load_month ORDER BY load_month""", conn)
        brands = pd.read_sql("""
            SELECT f.load_month, c.iata_code AS brand, COUNT_BIG(*) AS flights
            FROM core.fact_flights f JOIN core.dim_carrier c ON c.carrier_id = f.mkt_carrier_id
            GROUP BY f.load_month, c.iata_code""", conn)
        operators = pd.read_sql("""
            SELECT f.load_month, c.iata_code AS operator, COUNT_BIG(*) AS flights
            FROM core.fact_flights f JOIN core.dim_carrier c ON c.carrier_id = f.op_carrier_id
            GROUP BY f.load_month, c.iata_code""", conn)
        carriers = pd.read_sql("SELECT iata_code, carrier_name, carrier_type, is_brand, is_operator, "
                               "first_seen_month, last_seen_month FROM core.dim_carrier ORDER BY iata_code", conn)

    months = sorted(monthly["load_month"])
    lines += [f"Months loaded: **{len(months)}** ({months[0]} to {months[-1]}), "
              f"flights: **{monthly['flights'].sum():,}**", ""]
    expected = pd.period_range(months[0], months[-1], freq="M").strftime("%Y-%m").tolist()
    gaps = sorted(set(expected) - set(months))
    lines += [f"Missing months: {gaps or 'none'}", "", "## Monthly totals", "", monthly.to_markdown(index=False), ""]

    for title, df, col in [("Brands (marketing carriers)", brands, "brand"), ("Operating carriers", operators, "operator")]:
        pivot = df.pivot_table(index=col, columns="load_month", values="flights", aggfunc="sum")
        present = pivot.notna()
        summary = pd.DataFrame({
            "first_month": present.idxmax(axis=1),
            "last_month": present.iloc[:, ::-1].idxmax(axis=1),
            "months_present": present.sum(axis=1),
            "total_flights": pivot.sum(axis=1).astype("int64"),
        }).sort_values("total_flights", ascending=False)
        summary["gaps_inside_range"] = [
            int(((present.columns >= r.first_month) & (present.columns <= r.last_month) & ~present.loc[i]).sum())
            for i, r in summary.iterrows()]
        lines += [f"## {title}", "", summary.to_markdown(), ""]

    lines += ["## Carrier dimension", "", carriers.to_markdown(index=False), ""]

    codes = airport_codes_over_time()
    ids_multi = codes.groupby("airport_id")["code"].nunique()
    codes_multi = codes.groupby("code")["airport_id"].nunique()
    lines += ["## Airport ID vs IATA code across months", "",
              f"- Airport IDs seen: {codes['airport_id'].nunique()}, codes seen: {codes['code'].nunique()}",
              f"- IDs that used more than one code: {int((ids_multi > 1).sum())}",
              f"- Codes used by more than one ID: {int((codes_multi > 1).sum())}", ""]
    changed = codes[codes["airport_id"].isin(ids_multi[ids_multi > 1].index) | codes["code"].isin(codes_multi[codes_multi > 1].index)]
    if not changed.empty:
        detail = (changed.groupby(["airport_id", "code"])["month"].agg(["min", "max", "count"])
                  .rename(columns={"min": "first_month", "max": "last_month", "count": "months"}).reset_index())
        lines += [detail.to_markdown(index=False), ""]

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
