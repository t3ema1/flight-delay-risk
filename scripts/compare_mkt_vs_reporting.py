"""One-off check: compare the Marketing Carrier file with the Reporting Carrier file for the same month.

Usage:  .venv\\Scripts\\python scripts\\compare_mkt_vs_reporting.py 2026-09
Needs both data/raw/bts/bts_mkt_YYYY_MM.zip and bts_ontime_YYYY_MM.zip.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.analysis.profiling import read_bts_zip  # noqa: E402


def main(month: str) -> None:
    y, m = (int(x) for x in month.split("-"))
    raw = ROOT / "data" / "raw" / "bts"
    mkt = read_bts_zip(raw / f"bts_mkt_{y}_{m:02d}.zip")
    rep = read_bts_zip(raw / f"bts_ontime_{y}_{m:02d}.zip")

    print(f"marketing file: {len(mkt):,} rows x {mkt.shape[1]} cols | reporting file: {len(rep):,} rows x {rep.shape[1]} cols")
    new_cols = [c for c in mkt.columns if c not in rep.columns]
    gone_cols = [c for c in rep.columns if c not in mkt.columns]
    print(f"\ncolumns only in marketing file ({len(new_cols)}):")
    for c in new_cols:
        s = mkt[c]
        print(f"  {c:<50} null {100 * s.isna().mean():5.1f}%  distinct {s.nunique():>6}  e.g. {s.dropna().unique()[:4].tolist()}")
    print(f"\ncolumns only in reporting file ({len(gone_cols)}): {gone_cols}")

    # Same flights? Match on operating carrier + operating flight number + date + origin + scheduled departure.
    key_m = mkt[["FlightDate", "IATA_Code_Operating_Airline", "Flight_Number_Operating_Airline", "Origin", "CRSDepTime"]]
    key_m.columns = ["date", "carrier", "fno", "origin", "crs"]
    key_r = rep[["FlightDate", "Reporting_Airline", "Flight_Number_Reporting_Airline", "Origin", "CRSDepTime"]]
    key_r.columns = key_m.columns
    merged = key_m.merge(key_r, how="outer", indicator=True)
    print("\nflight match (operating carrier key):")
    print(merged["_merge"].value_counts().to_string())
    print(f"duplicate keys in marketing file: {key_m.duplicated().sum()}")

    print("\nmarketing brand -> operating carriers (% of brand's flights):")
    tab = pd.crosstab(mkt["IATA_Code_Marketing_Airline"], mkt["IATA_Code_Operating_Airline"], normalize="index") * 100
    for brand, row in tab.iterrows():
        parts = ", ".join(f"{op} {pct:.0f}%" for op, pct in row[row > 0.5].sort_values(ascending=False).items())
        print(f"  {brand}: {(mkt['IATA_Code_Marketing_Airline'] == brand).sum():>7,} flights -> {parts}")

    claim = (mkt["ArrDelay"] >= 180) | (mkt["Cancelled"] == 1) | (mkt["Diverted"] == 1)
    out = mkt.assign(claim=claim, on_time=(mkt["ArrDel15"] == 0))
    print("\nclaim rate by brand vs flown by own metal (operating == marketing) or partner:")
    out["own_metal"] = out["IATA_Code_Marketing_Airline"] == out["IATA_Code_Operating_Airline"]
    print((out.groupby(["IATA_Code_Marketing_Airline", "own_metal"])
              .agg(flights=("claim", "size"), claim_pct=("claim", "mean"), on_time_pct=("on_time", "mean"))
              .assign(claim_pct=lambda d: (100 * d.claim_pct).round(2), on_time_pct=lambda d: (100 * d.on_time_pct).round(1))
              .to_string()))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "2026-09")
