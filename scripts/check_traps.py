"""Discovery: test the known data traps on one BTS month and print evidence.

Usage:  .venv\\Scripts\\python scripts\\check_traps.py 2026-09
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.analysis.profiling import read_bts_zip  # noqa: E402
from src.pipeline.download import local_path  # noqa: E402

CAUSES = ["CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay"]


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main(month: str) -> None:
    y, m = (int(x) for x in month.split("-"))
    df = read_bts_zip(local_path(y, m))
    n = len(df)

    section("1. Grain: is one row = one flight?")
    key = ["FlightDate", "IATA_Code_Operating_Airline", "Flight_Number_Operating_Airline", "Origin", "CRSDepTime"]
    dup = df.duplicated(key, keep=False)
    print(f"rows sharing the natural key {key}: {dup.sum()}")
    key2 = ["FlightDate", "IATA_Code_Operating_Airline", "Flight_Number_Operating_Airline", "Origin"]
    print(f"rows sharing key without CRSDepTime: {df.duplicated(key2, keep=False).sum()}")
    print(f"'Flights' column values: {df['Flights'].unique().tolist()}")
    print(f"'Duplicate' column values: {df['Duplicate'].value_counts().to_dict()}")

    section("2. Cancelled / diverted flights and NULL arrival delay")
    status = pd.Series("completed", index=df.index)
    status[df["Diverted"] == 1] = "diverted"
    status[df["Cancelled"] == 1] = "cancelled"
    tab = pd.DataFrame({"flights": status.value_counts(),
                        "arr_delay_null": df["ArrDelay"].isna().groupby(status).sum()})
    tab["pct_of_all"] = (100 * tab["flights"] / n).round(2)
    print(tab.to_string())
    print(f"completed flights with NULL ArrDelay: {(df['ArrDelay'].isna() & (status == 'completed')).sum()}")
    print("cancellation codes (A=carrier, B=weather, C=NAS, D=security):")
    print(df.loc[df["Cancelled"] == 1, "CancellationCode"].value_counts(dropna=False).to_string())

    section("3. Claim rate: what happens if NULLs are dropped?")
    late3h = df["ArrDelay"] >= 180
    claim = late3h | (df["Cancelled"] == 1) | (df["Diverted"] == 1)
    print(f"correct claim rate (3h+ late OR cancelled OR diverted): {100 * claim.mean():.2f}%")
    print(f"  of which 3h+ late: {100 * late3h.mean():.2f}%, cancelled: {100 * df['Cancelled'].mean():.2f}%, "
          f"diverted: {100 * df['Diverted'].mean():.2f}%")
    naive = df.dropna(subset=["ArrDelay"])
    print(f"naive claim rate (rows with NULL ArrDelay dropped): {100 * (naive['ArrDelay'] >= 180).mean():.2f}%")
    print(f"on-time rate (ArrDel15 == 0, completed only): {100 * (naive['ArrDel15'] == 0).mean():.1f}%")

    section("4. Delay-cause columns")
    has_cause = df[CAUSES].notna().all(axis=1)
    print(f"rows with causes filled: {has_cause.sum():,}  |  rows with ArrDel15 == 1: {(df['ArrDel15'] == 1).sum():,}")
    print(f"causes filled but ArrDelay < 15: {(has_cause & (df['ArrDelay'] < 15)).sum()}")
    print(f"ArrDelay >= 15 but causes missing: {(~has_cause & (df['ArrDelay'] >= 15)).sum()}")
    diff = (df.loc[has_cause, CAUSES].sum(axis=1) - df.loc[has_cause, "ArrDelay"]).abs()
    print(f"cause minutes sum to ArrDelay exactly: {100 * (diff == 0).mean():.2f}% of rows (max gap {diff.max():.0f} min)")
    share = df.loc[has_cause, CAUSES].sum() / df.loc[has_cause, CAUSES].sum().sum() * 100
    print("share of delay minutes by cause (%):")
    print(share.round(1).to_string())

    section("5. Time format (local hhmm)")
    for col in ["CRSDepTime", "DepTime", "CRSArrTime", "ArrTime"]:
        print(f"{col}: values == 2400: {(df[col] == 2400).sum()}, minutes part >= 60: {((df[col] % 100) >= 60).sum()}")
    overnight_sched = df["CRSArrTime"] < df["CRSDepTime"]
    print(f"scheduled to arrive on the next day (CRSArrTime < CRSDepTime): {overnight_sched.sum():,}")
    print(f"departed after midnight on a later day (DepDelay > 0 and DepTime < CRSDepTime): "
          f"{((df['DepDelay'] > 0) & (df['DepTime'] < df['CRSDepTime'])).sum():,}")
    print(f"negative DepDelay (early departures): {(df['DepDelay'] < 0).sum():,}, min {df['DepDelay'].min():.0f} min")
    print("no timezone column in the file -> needs an external airport time-zone source")

    section("6. Carriers: marketing brand vs operating airline")
    for col in ["IATA_Code_Marketing_Airline", "IATA_Code_Operating_Airline"]:
        share = (100 * df[col].value_counts() / n).round(1)
        print(f"{col} ({share.size}): " + ", ".join(f"{k} {v}%" for k, v in share.items()))
    print(f"flights operated by a partner (operating != marketing): "
          f"{100 * (df['IATA_Code_Operating_Airline'] != df['IATA_Code_Marketing_Airline']).mean():.1f}%")
    ops_per_brand = df.groupby("IATA_Code_Operating_Airline")["IATA_Code_Marketing_Airline"].nunique()
    print(f"operating airlines flying for more than one brand: {ops_per_brand[ops_per_brand > 1].to_dict()}")

    section("7. Airport keys")
    pairs = pd.concat([df[["OriginAirportID", "Origin"]].set_axis(["id", "code"], axis=1),
                       df[["DestAirportID", "Dest"]].set_axis(["id", "code"], axis=1)]).drop_duplicates()
    print(f"airport IDs: {pairs['id'].nunique()}, codes: {pairs['code'].nunique()}, "
          f"ids with >1 code: {(pairs.groupby('id')['code'].nunique() > 1).sum()}, "
          f"codes with >1 id: {(pairs.groupby('code')['id'].nunique() > 1).sum()}")
    print(f"airports in US territories (state FIPS > 56): "
          f"{sorted(df.loc[df['OriginStateFips'] > 56, 'OriginState'].unique())}")

    section("8. Other sanity checks")
    print(f"missing tail number: {df['Tail_Number'].isna().sum()} rows "
          f"({df.loc[df['Tail_Number'].isna(), 'Cancelled'].mean() * 100:.0f}% of them cancelled)")
    print(f"DivAirportLandings distribution: {df['DivAirportLandings'].value_counts().sort_index().to_dict()}")
    print(f"diverted flights that reached destination: {(df['DivReachedDest'] == 1).sum()} "
          f"of {(df['Diverted'] == 1).sum()}")
    route_dist = df.groupby(["OriginAirportID", "DestAirportID"])["Distance"].nunique()
    print(f"routes with more than one distance value: {(route_dist > 1).sum()} of {len(route_dist)}")
    print(f"AirTime > ActualElapsedTime: {(df['AirTime'] > df['ActualElapsedTime']).sum()}")
    print(f"extreme delays > 24h: {(df['ArrDelay'] > 1440).sum()}")
    no_cause = df["ArrDel15"].eq(1) & df[CAUSES].sum(axis=1).eq(0)
    print(f"late flights with all causes = 0 (unattributed): {no_cause.sum()} "
          f"{df.loc[no_cause, 'IATA_Code_Operating_Airline'].value_counts().to_dict()}")
    print(f"DivAirportLandings == 9 rows: {(df['DivAirportLandings'] == 9).sum()}, all cancelled: "
          f"{df.loc[df['DivAirportLandings'] == 9, 'Cancelled'].eq(1).all()}")
    print(f"routes with < 30 flights this month: {(df.groupby(['Origin', 'Dest']).size() < 30).sum()} "
          f"of {df.groupby(['Origin', 'Dest']).ngroups}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "2026-09")
