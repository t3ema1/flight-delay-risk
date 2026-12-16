"""Numbers behind the insights memo (Phase 6): what should the company do, and what is it worth?

Usage:  python -m src.analysis.recommendations     (needs SQL Server on the first run; results are cached)

1. Shape of the bad year: did claims rise by the same points for every flight, or in proportion to the risk? (`shock.py`)
2. New prices: the latest two years of claims plus a flat shock charge, tested in calmer and worse years.
3. Regular updates: replay the latest year, updating prices with only the data that was published at the time.
4. Where to launch: which regions, airlines and airports reach the target in two different years?

Same method as `price_tiers.py` (four factors, four tiers), one policy per flight, before running costs.
Writes reports/analysis/recommendations_results.md and reports/figures/memo_launch_regions.png and q4_flat_shock.png.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from src.analysis import charts as ch
from src.analysis.data import query
from src.analysis.q3_q4_risk_pricing import (LOSS_RATIO, PAYOUT, PRICE_FACTORS as FACTORS, ROOT, TEST, TIER_NAMES,
                                             TIER_SHARES, TOP_ORIGINS, TRAIN, design, fit, price)
from src.analysis.shock import ShockTest, flat_charge, nearest_99, shock_chart, shape_of_rise

log = logging.getLogger(__name__)
OUT_MD = ROOT / "reports" / "analysis" / "recommendations_results.md"
TARGET_KEPT = 100 * (1 - LOSS_RATIO)
LATEST_TWO_YEARS = ("2024-10", "2026-09")
YEAR_BEFORE = ("2024-10", "2025-09")
BEFORE_THAT = ("2023-01", "2024-09")     # all data before YEAR_BEFORE, used to price it without looking ahead
PUBLICATION_LAG = 3                      # BTS publishes ~2 months after month end: for January, October is the latest
LARGE_AIRPORT = 60_000                   # departures a year

# US Census Bureau regions; anything else is a territory (Puerto Rico, Guam, ...)
REGIONS = {
    "West": "AK AZ CA CO HI ID MT NM NV OR UT WA WY",
    "Midwest": "IA IL IN KS MI MN MO ND NE OH SD WI",
    "Northeast": "CT MA ME NH NJ NY PA RI VT",
    "South": "AL AR DC DE FL GA KY LA MD MS NC OK SC TN TX VA WV",
}
STATE_REGION = {s: region for region, states in REGIONS.items() for s in states.split()}


@dataclass
class PriceList:
    """Four prices, plus the model that decides which flight gets which price."""
    model: object
    columns: pd.Index
    cuts: list[float]
    claim_rate: np.ndarray
    usd: np.ndarray

    @classmethod
    def from_months(cls, flights: pd.DataFrame, first: str, last: str) -> "PriceList":
        past = between(flights, (first, last)).groupby(FACTORS, as_index=False)[["flights", "claims"]].sum()
        model, columns = fit(past, FACTORS)
        past["p"] = np.asarray(model.fittedvalues)
        ranked = past.sort_values("p")
        cum = ranked.flights.cumsum() / ranked.flights.sum()
        cuts = [float(ranked.p[cum >= s].iloc[0]) for s in np.cumsum(TIER_SHARES)[:-1]]
        t = past.groupby(np.digitize(past.p, cuts, right=True))[["flights", "claims"]].sum()
        rate = t.claims / t.flights
        return cls(model, columns, cuts, rate.to_numpy(), rate.map(price).to_numpy())

    @property
    def exact(self) -> np.ndarray:
        """Prices before rounding: expected claims / target loss ratio."""
        return self.claim_rate * PAYOUT / LOSS_RATIO

    def at(self, usd: np.ndarray) -> "PriceList":
        """The same four groups of flights, at other prices."""
        return replace(self, usd=np.asarray(usd))

    def expected(self, flights: pd.DataFrame) -> pd.DataFrame:
        """Add the expected claim rate (p) to every row."""
        combos = flights[FACTORS].drop_duplicates()
        p = np.asarray(self.model.predict(design(combos, FACTORS, self.columns)))
        rows = flights.merge(combos.assign(p=p), on=FACTORS, validate="many_to_one")
        return rows.groupby(FACTORS, as_index=False).agg(flights=("flights", "sum"), claims=("claims", "sum"), p=("p", "first"))

    def sell(self, flights: pd.DataFrame) -> pd.DataFrame:
        """One policy per flight: add tier, money collected and money paid out."""
        combos = flights[FACTORS].drop_duplicates()
        p = np.asarray(self.model.predict(design(combos, FACTORS, self.columns)))
        out = flights.merge(combos.assign(tier=np.digitize(p, self.cuts, right=True)), on=FACTORS, validate="many_to_one")
        out["collected"] = out.flights * self.usd[out.tier]
        out["paid"] = out.claims * PAYOUT
        return out


def between(df: pd.DataFrame, months: tuple[str, str]) -> pd.DataFrame:
    return df[df.year_month.between(*months)]


def load_flights() -> pd.DataFrame:
    """Grain: month x airline (brand) x departure airport x time band. Airlines still flying only."""
    df = query("""
        SELECT year_month, brand_code, origin, origin_state, dep_band,
               COUNT_BIG(*) AS flights, SUM(CAST(is_claim AS int)) AS claims
        FROM mart.v_flights_enriched
        WHERE is_active_brand = 1
        GROUP BY year_month, brand_code, origin, origin_state, dep_band""")
    df["month"] = df.year_month.str[-2:].astype(int)
    busiest = between(df, TRAIN).groupby("origin").flights.sum().nlargest(TOP_ORIGINS).index
    df["origin_grp"] = df.origin.where(df.origin.isin(busiest), "Other")
    df["region"] = df.origin_state.map(STATE_REGION).fillna("Territories")
    return df


def money(sold: pd.DataFrame, claims_factor: float = 1.0) -> dict[str, float]:
    collected, paid = sold.collected.sum(), sold.paid.sum() * claims_factor
    return {"Average price": collected / sold.flights.sum(), "Collected $M": collected / 1e6, "Paid out $M": paid / 1e6,
            "Kept $M": (collected - paid) / 1e6, "Kept of every $100": 100 * (1 - paid / collected)}


def kept_by_tier(sold: pd.DataFrame) -> np.ndarray:
    t = sold.groupby("tier")[["collected", "paid"]].sum()
    return (100 * (1 - t.paid / t.collected)).to_numpy()


def shape_row(label: str, t: ShockTest) -> dict[str, object]:
    return {"Year": label, "Rise, claims per 100 flights": t.points, "Rise, %": 100 * (t.ratio - 1),
            "Typical miss: same points for every flight": t.error_flat, "Typical miss: same % for every flight": t.error_share}


def replay(flights: pd.DataFrame, every: int) -> pd.DataFrame:
    """Sell the test year, updating prices every `every` months from the 24 months published at that moment."""
    sold = []
    for i, month in enumerate(pd.period_range(*TEST, freq="M")):
        if i % every == 0:
            last = month - PUBLICATION_LAG
            prices = PriceList.from_months(flights, str(last - 23), str(last))
        sold.append(prices.sell(flights[flights.year_month == str(month)]))
    return pd.concat(sold)


def two_years(first: pd.DataFrame, second: pd.DataFrame, by: str) -> pd.DataFrame:
    """Kept of every $100 by group, in two years that were each priced only with earlier data."""
    def one(sold: pd.DataFrame) -> pd.DataFrame:
        g = sold.groupby(by)[["flights", "claims", "collected", "paid"]].sum()
        return pd.DataFrame({"flights": g.flights, "claims": 100 * g.claims / g.flights,
                             "kept": 100 * (1 - g.paid / g.collected), "kept_m": (g.collected - g.paid) / 1e6})
    a, b = one(first), one(second)
    return pd.DataFrame({"Flights, latest year": b.flights, "Claims per 100, year before": a.claims,
                         "Claims per 100, latest year": b.claims, "Kept of $100, year before": a.kept,
                         "Kept of $100, latest year": b.kept, "Kept $M, latest year": b.kept_m,
                         "flights_before": a.flights}).dropna()


def region_chart(regions: pd.DataFrame) -> None:
    """The memo's only chart: kept of every $100 by region, in two years, against the target."""
    r = regions.drop(index="Territories")
    a, b = r["Kept of $100, year before"], r["Kept of $100, latest year"]
    if list(r.index[(a >= TARGET_KEPT) & (b >= TARGET_KEPT)]) != ["West"]:
        raise ValueError("the chart title no longer matches the data")
    fig, ax = ch.new_figure(8, 3.1)
    x = np.arange(len(r))
    for shift, values, color, label in [(-0.18, a, ch.SERIES[0], "Oct 2024 – Sep 2025"),
                                        (0.18, b, ch.SERIES[1], "Oct 2025 – Sep 2026")]:
        ax.bar(x + shift, values, width=0.34, color=color, edgecolor="white", linewidth=2, label=label)
        for xi, v in zip(x, values):
            ax.text(xi + shift, v + 1, f"\\${v:.0f}", ha="center", fontsize=9, color=ch.INK)
    ax.axhline(TARGET_KEPT, color=ch.INK_2, linewidth=1.2, linestyle=(0, (4, 3)), zorder=0.8)
    ax.text(len(r) - 0.48, TARGET_KEPT, f" Target \\${TARGET_KEPT:.0f}", va="center", fontsize=9, color=ch.INK_2)
    ax.set_xticks(x, r.index)
    ax.set_xlim(-0.5, len(r) - 0.5)
    ax.set_ylim(0, a.max() * 1.15)
    ax.yaxis.set_major_formatter(lambda v, _: f"\\${v:.0f}")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", ncol=2)
    ax.set_title("Only the West beat the target in both years")
    ch.subtitle(ax, "Kept of every \\$100 collected, by region of departure, at prices based on earlier data")
    ch.save(fig, "memo_launch_regions")


def table(df: pd.DataFrame, index: bool = True) -> str:
    out = df.drop(columns="flights_before", errors="ignore").copy()
    for c in out.columns:
        if c.startswith("Flights"):
            out[c] = out[c].map("{:,.0f}".format)
    return out.to_markdown(index=index, floatfmt=",.2f")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    flights = load_flights()
    latest, before = between(flights, TEST), between(flights, YEAR_BEFORE)
    today = PriceList.from_months(flights, *TRAIN)
    earlier = PriceList.from_months(flights, *BEFORE_THAT)

    # ---------------- 1. did the bad year add the same points to every flight?
    shape, shape_before = shape_of_rise(today.expected(latest)), shape_of_rise(earlier.expected(before))
    shock_chart(shape)
    # two ways to collect the same extra money in the latest year, starting from the exact planned prices
    exact = today.at(today.exact)
    sold_exact = exact.sell(latest)
    extra = flat_charge(sold_exact.flights, sold_exact.claims, sold_exact.collected / sold_exact.flights, PAYOUT, LOSS_RATIO)
    times = 1 + extra / money(sold_exact)["Average price"]
    flat_usd, share_usd = today.exact + extra, today.exact * times
    rules = pd.DataFrame({"Tier": TIER_NAMES, "Exact planned price": today.exact, "Kept of $100": kept_by_tier(sold_exact),
                          f"Price + ${extra:.2f} each": flat_usd,
                          "Kept of $100, flat": kept_by_tier(today.at(flat_usd).sell(latest)),
                          f"Price + {100 * (times - 1):.0f}% each": share_usd,
                          "Kept of $100, proportional": kept_by_tier(today.at(share_usd).sell(latest))})

    # ---------------- 2. new prices = latest two years + flat shock charge, to the nearest .99
    base = PriceList.from_months(flights, *LATEST_TWO_YEARS)
    sold_base = base.at(base.exact).sell(latest)
    charge = round(flat_charge(sold_base.flights, sold_base.claims, sold_base.collected / sold_base.flights, PAYOUT,
                               LOSS_RATIO), 1)
    new = base.at([nearest_99(p + charge) for p in base.exact])
    steps = pd.DataFrame({"Tier": TIER_NAMES, "Claims per 100": 100 * base.claim_rate, "Exact price": base.exact,
                          "Shock charge": charge, "Together": base.exact + charge, "New price": new.usd})

    def kept(prices: PriceList, months: pd.DataFrame) -> float:
        return money(prices.sell(months))["Kept of every $100"]
    rounding = pd.DataFrame([
        {"Prices": "Planned", "Year": "Oct 2025 - Sep 2026 (the test year)", "At exact prices": kept(exact, latest),
         "At .99 prices": kept(today, latest)},
        {"Prices": "Same method, one year earlier", "Year": "Oct 2024 - Sep 2025",
         "At exact prices": kept(earlier.at(earlier.exact), before), "At .99 prices": kept(earlier, before)},
        {"Prices": "New, without the shock charge", "Year": "Oct 2025 - Sep 2026, if it repeats",
         "At exact prices": kept(base.at(base.exact), latest),
         "At .99 prices": kept(base.at([nearest_99(p) for p in base.exact]), latest)},
        {"Prices": "New, with the shock charge", "Year": "Oct 2025 - Sep 2026, if it repeats",
         "At exact prices": kept(base.at(base.exact + charge), latest), "At .99 prices": kept(new, latest)}])
    # another surprise of the same size, on top of what the new prices expect
    hit = 100 * base.claim_rate + shape.points
    mix = sold_base.groupby("tier").flights.sum().to_numpy()
    again = pd.DataFrame({"Tier": TIER_NAMES, "Claims per 100": hit, "New price": new.usd,
                          "Kept of $100": 100 * (1 - hit / new.usd)})
    again_all = 100 * (1 - (mix * hit).sum() / (mix * new.usd).sum())

    prices = pd.DataFrame({"Tier": TIER_NAMES, "Planned price": today.usd, "New price": new.usd,
                           "Claims per 100 (planned prices)": 100 * today.claim_rate,
                           "Claims per 100 (new prices)": 100 * new.claim_rate})
    sold_today, sold_new = today.sell(latest), new.sell(latest)
    futures = []
    for label, months, factor in [("A calmer year (like Oct 2024 - Sep 2025)", before, 1.0),
                                  ("The latest year again", latest, 1.0),
                                  ("Claims 10% higher than the latest year", latest, 1.1),
                                  ("Claims rise 28% again", latest, latest.claims.sum() / latest.flights.sum()
                                   / (before.claims.sum() / before.flights.sum()))]:
        a, b = money(today.sell(months), factor), money(new.sell(months), factor)
        futures.append({"If next year is...": label, "Planned prices: kept of $100": a["Kept of every $100"],
                        "New prices: kept of $100": b["Kept of every $100"], "Planned prices: kept $M": a["Kept $M"],
                        "New prices: kept $M": b["Kept $M"]})
    per_policy = {k: (s.collected.sum() - s.paid.sum()) / s.flights.sum() for k, s in
                  {"today": sold_today, "new": sold_new}.items()}
    can_lose = 100 * (1 - per_policy["today"] / per_policy["new"])

    # ---------------- 3. regular updates
    updates = [{"Prices updated": "Never (planned prices)", **money(sold_today)}]
    for label, every in [("Every 6 months", 6), ("Every 3 months", 3), ("Every month", 1)]:
        sold = replay(flights, every)
        updates.append({"Prices updated": label, **money(sold)})
    november = between(sold, ("2025-11", "2025-11"))                  # from the monthly replay
    november_kept = (november.collected.sum() - november.paid.sum()) / 1e6

    # ---------------- 4. where to launch (each year priced only with data from before it)
    first = earlier.sell(before)
    regions_exact = two_years(earlier.at(earlier.exact).sell(before), sold_exact, "region")[
        ["Kept of $100, year before", "Kept of $100, latest year"]].sort_values("Kept of $100, latest year", ascending=False)
    regions = two_years(first, sold_today, "region").sort_values("Kept of $100, latest year", ascending=False)
    region_chart(regions)
    brands = two_years(first, sold_today, "brand_code").sort_values("Kept of $100, latest year", ascending=False)
    airports = two_years(first, sold_today, "origin")
    airports = airports[(airports["Flights, latest year"] >= LARGE_AIRPORT) & (airports.flights_before >= LARGE_AIRPORT)]
    airports = airports.sort_values("Kept of $100, latest year", ascending=False)
    looked_good = airports.index[airports["Kept of $100, year before"] >= TARGET_KEPT]
    others = airports.index.difference(looked_good)
    good_later = money(sold_today[sold_today.origin.isin(looked_good)])["Kept of every $100"]
    others_later = money(sold_today[sold_today.origin.isin(others)])["Kept of every $100"]
    west_today, west_new = (s[s.region == "West"] for s in (sold_today, sold_new))
    west_months = west_today.groupby("year_month")[["collected", "paid"]].sum()
    west_losing = list(west_months.index[west_months.paid > west_months.collected])

    md = ["# Numbers behind the insights memo (generated by `src/analysis/recommendations.py`)", "",
          f"One policy per flight, ${PAYOUT:.0f} per claim, before running costs. Airlines still flying in {TEST[1]}. "
          f"The target is to keep ${TARGET_KEPT:.0f} of every $100 collected. Latest year = {TEST[0]} to {TEST[1]}.", "",
          "## 1. Did the bad year add the same number of claims to every flight?", "",
          f"Flights are sorted by expected risk and cut into {len(shape.groups)} equal groups. If claims rise by the same "
          "*points* everywhere, a surprise costs the same dollars on a cheap and on an expensive policy. If they rise by the same "
          "*percentage*, risky flights are hit hardest. The smaller miss is the better explanation.", "",
          table(pd.DataFrame([shape_row("Oct 2025 - Sep 2026", shape), shape_row("Oct 2024 - Sep 2025", shape_before)]), False), "",
          "![Flat shock](../figures/q4_flat_shock.png)", "",
          f"**The rise was flat:** about {shape.points:.1f} extra claims per 100 flights, for safe and risky flights. The price rule "
          "(claims / 0.60) adds a margin in proportion to the price, so the cheapest price had the smallest buffer.", "",
          "Two ways to collect the same extra money in the test year. The size is chosen with hindsight; the comparison is about "
          "the *shape*:", "", table(rules, False), "",
          f"A flat amount lifts the cheapest price from {rules['Kept of $100'][0]:.0f} to {rules['Kept of $100, flat'][0]:.0f} kept of "
          f"$100. The same money added as a percentage leaves it at {rules['Kept of $100, proportional'][0]:.0f}.", "",
          "## 2. New prices", "",
          f"Planned prices use claims from {TRAIN[0]} to {TRAIN[1]}, rounded up to .99. The new prices use the latest two years, "
          f"{LATEST_TWO_YEARS[0]} to {LATEST_TWO_YEARS[1]}, plus a flat **shock charge of ${charge:.2f}** per policy, rounded to the "
          "*nearest* .99.", "", table(steps, False), "",
          f"**Where does ${charge:.2f} come from?** It is what every policy needs, at exact prices, to keep ${TARGET_KEPT:.0f} of every "
          f"$100 if the latest year repeats. It pays for {charge * LOSS_RATIO:.1f} extra claims per 100 flights. The size rests on one "
          "bad year, so it is a business choice, not a law.", "",
          "### How much depends on rounding?", "", "Kept of every $100:", "", table(rounding, False), "",
          "The planned result was helped by rounding up. The new prices don't need that help: the shock charge does the work on "
          "purpose.", "",
          "### What the new prices would keep", "", table(prices, False), "",
          f"Average price: ${money(sold_today)['Average price']:.2f} planned, ${money(sold_new)['Average price']:.2f} new.", "",
          table(pd.DataFrame(futures), False), "",
          f"**Another surprise of the same size** (+{shape.points:.2f} claims per 100 flights on top of what the new prices expect): "
          f"the insurer keeps ${again_all:.0f} of every $100, and no tier loses money.", "", table(again, False), "",
          "**Limit:** the new prices already include the latest year, so \"the latest year again\" shows what happens if it "
          "repeats. It is not a test on unseen data.", "",
          f"**What if higher prices reduce sales?** At the latest year's claims, the new prices keep "
          f"${per_policy['new']:.2f} per policy instead of ${per_policy['today']:.2f}. We would still keep more money in "
          f"total unless sales fall by more than **{can_lose:.0f}%** (if the lost customers are average risks)."
          "", "",
          "## 3. Do regular price updates help?", "",
          f"The latest year replayed. Each update uses the 24 months that were already published ({PUBLICATION_LAG} months' "
          "delay).", "", table(pd.DataFrame(updates), False), "",
          f"November 2025, with monthly updates, keeps {november_kept:+.1f} $M. No update could have known about the flight cuts.", "",
          "## 4. Where to launch", "",
          f"Each year is priced only with data from before it: the year before ({YEAR_BEFORE[0]} to {YEAR_BEFORE[1]}) with "
          f"{BEFORE_THAT[0]} to {BEFORE_THAT[1]}, the latest year with {TRAIN[0]} to {TRAIN[1]}. All flights together kept "
          f"${money(first)['Kept of every $100']:.0f} of every $100 in the year before and "
          f"${money(sold_today)['Kept of every $100']:.0f} in the latest year.", "",
          "### Regions (US Census Bureau, by departure airport)", "", table(regions), "",
          "The same comparison at exact prices, without the help of rounding (kept of every $100):", "", table(regions_exact), "",
          f"West in the latest year: {100 * west_today.flights.sum() / sold_today.flights.sum():.0f}% of flights, months that "
          f"lost money: {', '.join(west_losing) or 'none'}. With the new prices, the West would keep "
          f"${money(west_new)['Kept of every $100']:.0f} of every $100 if the latest year repeated.", "",
          "### Airlines", "", table(brands), "",
          f"### Large airports ({LARGE_AIRPORT:,}+ departures in both years)", "", table(airports), "",
          f"**Don't pick single airports from one good year.** {len(looked_good)} of these {len(airports)} airports reached the "
          f"target in the year before. In the latest year, they kept ${good_later:.0f} of every $100 and the others "
          f"${others_later:.0f}, so the first year did not tell us which airports would do well.", ""]
    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    log.info("wrote %s", OUT_MD.relative_to(ROOT))


if __name__ == "__main__":
    main()
