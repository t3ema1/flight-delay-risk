"""Save the recommended price tiers to SQL Server, so Power BI and the monthly report can use them.

Usage:  python -m src.analysis.price_tiers

Uses the simple version recommended in Phase 4: four factors (month, departure time, airline, departure airport).
The prices are based on Oct 2023 - Sep 2025, the same window as the Phase 4 back-test. Safe to re-run: both tables are
replaced in one transaction.
"""
from __future__ import annotations

import itertools
import logging

import numpy as np
import pandas as pd

from src.analysis.data import query
from src.analysis.q3_q4_risk_pricing import (LOSS_RATIO, PAYOUT, TIER_NAMES, TIER_SHARES, TRAIN, design, fit,
                                             load_cells, price)
from src.pipeline.db import connect

log = logging.getLogger(__name__)
SIMPLE_FACTORS = ["brand_code", "dep_band", "month", "origin_grp"]
BAND_ORDER = {"Early 05-08": 1, "Morning 09-11": 2, "Midday 12-14": 3, "Afternoon 15-17": 4, "Evening 18-20": 5,
              "Night 21-04": 6}


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (tiers: one row per tier, price_list: one row per airline x airport group x month x time band)."""
    cells = load_cells()
    train = (cells[cells.period == "train"].groupby(SIMPLE_FACTORS, as_index=False)[["flights", "claims"]].sum())
    model, cols = fit(train, SIMPLE_FACTORS)
    train["p"] = np.asarray(model.fittedvalues)

    ranked = train.sort_values("p").reset_index(drop=True)
    cum = ranked.flights.cumsum() / ranked.flights.sum()
    cuts = [float(ranked.p[cum >= s].iloc[0]) for s in np.cumsum(TIER_SHARES)[:-1]]

    def tier_id(p: pd.Series) -> np.ndarray:
        return np.digitize(p, cuts, right=True) + 1

    train["tier_id"] = tier_id(train.p)
    t = train.groupby("tier_id")[["flights", "claims"]].sum()
    rate = t.claims / t.flights
    tiers = pd.DataFrame({"tier_id": t.index, "tier_name": [TIER_NAMES[i - 1] for i in t.index],
                          "price_usd": rate.map(price).to_numpy(),
                          "exact_price_usd": (rate * PAYOUT / LOSS_RATIO).to_numpy(),
                          "expected_claim_rate": rate.to_numpy()})

    # every possible combination, so any flight of a priced airline finds its tier
    grid = pd.DataFrame(itertools.product(*(sorted(train[f].unique()) for f in SIMPLE_FACTORS)), columns=SIMPLE_FACTORS)
    grid["predicted_claim_rate"] = np.asarray(model.predict(design(grid, SIMPLE_FACTORS, cols)))
    grid["tier_id"] = tier_id(grid.predicted_claim_rate)

    carriers = query("SELECT carrier_id, iata_code FROM core.dim_carrier WHERE is_brand = 1").set_index("iata_code")
    airports = query("SELECT airport_id, iata_code FROM core.dim_airport").set_index("iata_code")
    grid["mkt_carrier_id"] = grid.brand_code.map(carriers.carrier_id)
    grid["origin_group_id"] = grid.origin_grp.map(airports.airport_id).where(grid.origin_grp != "Other", 0)
    grid["dep_band_order"] = grid.dep_band.map(BAND_ORDER)
    cols_out = ["mkt_carrier_id", "origin_group_id", "month", "dep_band_order", "predicted_claim_rate", "tier_id"]
    if grid[cols_out].isna().any().any():
        raise ValueError("an airline, airport or time band could not be matched to its ID")
    return tiers, grid[cols_out].astype({"mkt_carrier_id": int, "origin_group_id": int})


def save(tiers: pd.DataFrame, price_list: pd.DataFrame) -> None:
    with connect(autocommit=False) as conn:
        cur = conn.cursor()
        cur.fast_executemany = True
        cur.execute("DELETE FROM mart.price_list; DELETE FROM mart.price_tier;")
        cur.executemany(
            "INSERT mart.price_tier (tier_id, tier_name, price_usd, exact_price_usd, expected_claim_rate, payout_usd, "
            "target_loss_ratio, priced_from, priced_to) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(int(r.tier_id), r.tier_name, round(r.price_usd, 2), round(r.exact_price_usd, 4),
              round(r.expected_claim_rate, 6), PAYOUT, LOSS_RATIO, *TRAIN) for r in tiers.itertuples()])
        cur.executemany("INSERT mart.price_list VALUES (?, ?, ?, ?, ?, ?)",
                        [(int(a), int(b), int(c), int(d), round(float(p), 6), int(t))
                         for a, b, c, d, p, t in price_list.itertuples(index=False)])
        conn.commit()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    tiers, price_list = build()
    save(tiers, price_list)
    log.info("saved %d tiers and %d price-list rows\n%s", len(tiers), len(price_list), tiers.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
