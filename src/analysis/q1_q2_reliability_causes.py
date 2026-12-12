"""Q1 (reliability landscape) and Q2 (delay causes).

Usage:  python -m src.analysis.q1_q2_reliability_causes
Outputs: reports/figures/q1_*.png, q2_*.png and reports/analysis/q1_q2_results.md
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.analysis import charts as ch
from src.analysis.data import add_rates, aggregate, query

OUT_MD = Path(__file__).resolve().parents[2] / "reports" / "analysis" / "q1_q2_results.md"
# Plain-language names for the BTS delay-cause columns (BTS: LateAircraft, Carrier, NAS, Weather, Security)
CAUSES = {"late_aircraft_min": "Late incoming plane", "carrier_min": "Airline issues",
          "nas_min": "Air traffic & congestion", "weather_min": "Extreme weather", "security_min": "Security"}
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
COUNT_COLS = ["flights", "completed", "on_time", "cancelled", "diverted", "late_3h", "claims", *CAUSES]


def roll(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Re-aggregate the cube to coarser grain and recompute rates."""
    return add_rates(df.groupby(by, as_index=False)[COUNT_COLS].sum())


def fmt_table(df: pd.DataFrame, cols: dict[str, str], digits: int = 2) -> str:
    out = df[list(cols)].rename(columns=cols).copy()
    for c in out.columns:
        if pd.api.types.is_float_dtype(out[c]):
            out[c] = out[c].round(digits)
    if "Flights" in out.columns:
        out["Flights"] = out["Flights"].map("{:,.0f}".format)
    return out.to_markdown(index=False)


def main() -> None:
    cube = aggregate(["year", "month", "brand_code", "brand_name", "is_active_brand", "is_partner_operated",
                      "crs_dep_hour", "dep_band_order", "dep_band", "day_of_week", "day_name"])
    airports = aggregate(["origin", "origin_region"])
    cancels = aggregate(["month", "cancellation_code"], where="is_cancelled = 1")
    md = ["# Q1 & Q2 results (generated)", "",
          f"Data: {cube['flights'].sum():,} flights, Jan 2023 – Sep 2026. Rates: on-time over completed flights; "
          "claim, cancelled and 3h-late over all scheduled flights.", ""]

    # ---------- Q1: overall + by year ----------
    total = roll(cube.assign(all=1), ["all"]).iloc[0]
    md += ["## Q1. Reliability landscape", "",
           f"**Overall:** on-time {total.on_time_pct:.1f}%, cancelled {total.cancelled_pct:.2f}%, "
           f"diverted {total.diverted_pct:.2f}%, 3h+ late {total.late_3h_pct:.2f}%, **claim rate {total.claim_pct:.2f}%**.", ""]
    yearly = roll(cube, ["year"])
    md += ["### By year (2026 = Jan–Sep only)", "",
           fmt_table(yearly, {"year": "Year", "flights": "Flights", "on_time_pct": "On-time %",
                              "cancelled_pct": "Cancelled %", "claim_pct": "Claim %"}), ""]

    # ---------- Q1: brands ----------
    brands = roll(cube, ["brand_code", "brand_name", "is_active_brand"]).sort_values("claim_pct")
    active = brands[brands.is_active_brand == 1]
    fig, ax = ch.new_figure(8, 4)
    ch.hbar(ax, list(active.brand_name), list(active.claim_pct), fmt="{:.2f}%")
    ax.set_xlabel("Claim rate (% of scheduled flights)")
    ax.set_title(f"Claim risk differs {active.claim_pct.max() / active.claim_pct.min():.1f}x between airlines")
    ch.subtitle(ax, "Share of flights that arrived 3h+ late, were cancelled or diverted. "
                    "Airlines still flying in Sep 2026, Jan 2023 – Sep 2026")
    ch.save(fig, "q1_claim_rate_by_brand")
    md += ["### By brand (marketing carrier)", "", "![Claim rate by brand](../figures/q1_claim_rate_by_brand.png)", "",
           fmt_table(brands, {"brand_name": "Brand", "is_active_brand": "Active", "flights": "Flights",
                              "on_time_pct": "On-time %", "cancelled_pct": "Cancelled %", "late_3h_pct": "3h+ late %",
                              "claim_pct": "Claim %"}), ""]

    # ---------- Q1: partner-operated vs own aircraft ----------
    part = roll(cube[cube.brand_code.isin(["AA", "DL", "UA", "AS"])]
                .assign(is_partner_operated=lambda d: d.is_partner_operated.astype(bool)),
                ["brand_name", "is_partner_operated"])
    pv = part.pivot(index="brand_name", columns="is_partner_operated", values="claim_pct").rename(
        columns={False: "Own aircraft", True: "Partner-operated"})
    share = part.pivot(index="brand_name", columns="is_partner_operated", values="flights")
    pv["Partner share of flights %"] = 100 * share[True] / share.sum(axis=1)
    pv["Partner vs own (pp)"] = pv["Partner-operated"] - pv["Own aircraft"]
    md += ["### Own aircraft vs regional partner (claim %)", "", pv.round(2).to_markdown(), ""]

    # ---------- Q1: seasonality ----------
    # (month chart: see q3_risk_by_factor, which shows the same pattern like-for-like)
    by_month = roll(cube, ["month"])
    md += ["### Seasonality (all years)", "",
           fmt_table(by_month, {"month": "Month", "flights": "Flights", "on_time_pct": "On-time %",
                                "cancelled_pct": "Cancelled %", "claim_pct": "Claim %"}), ""]

    # ---------- Q1: hour of day ----------
    hours = roll(cube, ["crs_dep_hour"]).sort_values("crs_dep_hour")
    bands = roll(cube, ["dep_band_order", "dep_band"]).sort_values("dep_band_order")
    md += ["### Time of day", "",
           fmt_table(hours[hours.crs_dep_hour >= 5], {"crs_dep_hour": "Departure hour", "flights": "Flights",
                                                      "claim_pct": "Claim %"}), "",
           fmt_table(bands, {"dep_band": "Departure band", "flights": "Flights", "on_time_pct": "On-time %",
                             "claim_pct": "Claim %"}), ""]

    dow = roll(cube, ["day_of_week", "day_name"]).sort_values("day_of_week")
    md += ["### Day of week", "", fmt_table(dow, {"day_name": "Day", "flights": "Flights",
                                                 "on_time_pct": "On-time %", "claim_pct": "Claim %"}), ""]

    # ---------- Q1: airports ----------
    big = airports[airports.flights >= 100_000].sort_values("claim_pct")
    cols = {"origin": "Airport", "origin_region": "Region", "flights": "Flights", "on_time_pct": "On-time %",
            "cancelled_pct": "Cancelled %", "claim_pct": "Claim %"}
    md += [f"### Departure airports ({len(big)} airports with 100k+ departures)", "",
           "**Lowest claim rate**", "", fmt_table(big.head(10), cols), "",
           "**Highest claim rate**", "", fmt_table(big.tail(10).iloc[::-1], cols), ""]
    top = big.sort_values("flights", ascending=False).head(20).sort_values("claim_pct", ascending=False)
    cities = query("SELECT iata_code, city_name FROM core.dim_airport")
    city = {r.iata_code: str(r.city_name).split(",")[0] for r in cities.itertuples()}
    top["label"] = [f"{c} {city.get(c, '')}".strip() for c in top.origin]
    fig, ax = ch.new_figure(8, 5.4)
    worst3 = set(top.head(3).label)
    ch.hbar(ax, list(top.label), list(top.claim_pct), highlight=worst3, fmt="{:.1f}%")
    ax.set_xlabel("Claim rate (% of departing flights)")
    ax.set_title("New York and Washington airports carry the most risk")
    ch.subtitle(ax, "Share of departing flights with a claim, 20 busiest airports, Jan 2023 – Sep 2026. "
                    "Highest three highlighted")
    ch.save(fig, "q1_claim_rate_busiest_airports")
    md += ["![Busiest airports](../figures/q1_claim_rate_busiest_airports.png)", ""]

    # ---------- Q2: causes ----------
    cause_tot = cube[list(CAUSES)].sum()
    share = (100 * cause_tot / cause_tot.sum()).rename(index=CAUSES)
    md += ["## Q2. Delay causes", "", "### Share of all delay minutes (flights arriving 15+ min late)", "",
           share.round(1).rename("Share %").to_frame().to_markdown(), ""]

    # minutes per scheduled flight, by departure hour, stacked by cause
    hrs = roll(cube, ["crs_dep_hour"]).sort_values("crs_dep_hour")
    hrs = hrs[hrs.crs_dep_hour >= 5]
    fig, ax = ch.new_figure(8.5, 4.4)
    bottom = np.zeros(len(hrs))
    for i, (col, name) in enumerate(CAUSES.items()):
        if col == "security_min":                                # 0.2% of minutes: invisible, noted in subtitle
            continue
        vals = (hrs[col] / hrs.flights).to_numpy()
        ax.bar(hrs.crs_dep_hour, vals, bottom=bottom, width=0.75, color=ch.SERIES[i], label=name,
               edgecolor="white", linewidth=1.5)
        bottom += vals
    ax.set_xticks(hrs.crs_dep_hour, [f"{h:02d}" for h in hrs.crs_dep_hour])
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("Scheduled departure hour (local)")
    ax.set_ylabel("Minutes of delay per flight")
    ax.legend(ncols=4, loc="upper left", bbox_to_anchor=(0, -0.16))
    ax.set_title("Delays pile up through the day: a late plane makes its next flight late too")
    ch.subtitle(ax, "Average minutes of delay per flight, split by cause, by scheduled departure hour "
                    "(security: under 0.1 min, not shown)")
    ch.save(fig, "q2_delay_causes_by_hour")
    h = hrs.set_index("crs_dep_hour")
    per_flight = pd.DataFrame({name: h[col] / h.flights for col, name in CAUSES.items()})
    md += ["![Causes by hour](../figures/q2_delay_causes_by_hour.png)", "",
           "Delay minutes per flight by cause, selected hours:", "",
           per_flight.loc[[h_ for h_ in [6, 9, 12, 15, 18, 21] if h_ in per_flight.index]].round(1).to_markdown(), ""]

    # cause share by calendar month (100% stacked)
    mon = roll(cube, ["month"]).sort_values("month")
    shares = mon[list(CAUSES)].div(mon[list(CAUSES)].sum(axis=1), axis=0) * 100
    md += ["### Cause mix by month (share of delay minutes, %): barely changes through the year", "",
           shares.set_axis(mon.month).rename(columns=CAUSES).round(1).to_markdown(), ""]

    # carrier-controllable share by brand
    b = cube[cube.is_active_brand == 1].groupby("brand_name")[list(CAUSES)].sum()
    ctrl = pd.DataFrame({
        "Carrier-caused %": 100 * b["carrier_min"] / b.sum(axis=1),
        "Late aircraft %": 100 * b["late_aircraft_min"] / b.sum(axis=1),
        "NAS %": 100 * b["nas_min"] / b.sum(axis=1),
        "Weather %": 100 * b["weather_min"] / b.sum(axis=1),
    }).sort_values("Carrier-caused %", ascending=False)
    md += ["### Cause mix by brand (share of each brand's delay minutes)", "", ctrl.round(1).to_markdown(), ""]

    # cancellations
    canc = cancels.groupby("cancellation_code", as_index=False)["flights"].sum()
    canc["share %"] = 100 * canc.flights / canc.flights.sum()
    canc["reason"] = canc.cancellation_code.map({"A": "Carrier", "B": "Weather", "C": "NAS", "D": "Security"})
    md += ["### Cancellation reasons", "", canc[["reason", "flights", "share %"]].round(1).to_markdown(index=False), ""]
    cm = cancels.pivot_table(index="month", columns="cancellation_code", values="flights", aggfunc="sum").fillna(0)
    # cancellation rate by month, stacked by reason (same colors as the delay-cause charts)
    # BTS codes: A carrier, B weather, C NAS (air traffic system), D security (~0.1%: omitted)
    reasons = [("B", "Weather", 3), ("A", "Airline issues", 1), ("C", "Air traffic & congestion", 2)]
    flights_m = mon.set_index("month").flights
    rate = 100 * cm.div(flights_m, axis=0)                      # % of scheduled flights
    cm = 100 * cm.div(cm.sum(axis=1), axis=0)                   # % of cancellations
    weather_total = float(canc.loc[canc.cancellation_code == "B", "share %"].iloc[0])
    fig, ax = ch.new_figure(8.5, 4.2)
    bottom = np.zeros(12)
    for code, name, color_i in reasons:
        vals = rate.reindex(range(1, 13))[code].fillna(0).to_numpy()
        ax.bar(range(1, 13), vals, bottom=bottom, width=0.75, color=ch.SERIES[color_i], label=name,
               edgecolor="white", linewidth=1.5)
        bottom += vals
    for m in cm["B"].nlargest(2).index:                          # label the two most weather-driven months
        ax.annotate(f"{cm.loc[m, 'B']:.0f}% weather", (m, bottom[m - 1]), xytext=(0, 4),
                    textcoords="offset points", ha="center", fontsize=8.5, color=ch.INK_2)
    ax.set_xticks(range(1, 13), MONTH_NAMES)
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, bottom.max() * 1.12)
    ax.set_ylabel("Cancelled flights (% of scheduled)")
    ax.legend(ncols=3, loc="upper left", bbox_to_anchor=(0, -0.08))
    ax.set_title(f"Weather causes {weather_total:.0f}% of cancellations, up to "
                 f"{cm['B'].max():.0f}% in {MONTH_NAMES[cm['B'].idxmax() - 1]}")
    ch.subtitle(ax, "Cancellation rate by reason and calendar month, all years (security-related: under 0.1%, not shown)")
    ch.save(fig, "q2_cancellation_reasons_by_month")
    tab = rate.rename(columns={c: n for c, n, _ in reasons})[[n for _, n, _ in reasons]]
    tab["Weather share of cancellations %"] = cm["B"]
    tab.index = MONTH_NAMES
    md += ["![Cancellation reasons by month](../figures/q2_cancellation_reasons_by_month.png)", "",
           "Cancellation rate by reason (% of scheduled flights) and weather's share of cancellations:", "",
           tab.round(2).to_markdown(), ""]

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
