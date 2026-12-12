"""Q5 (monitoring): what changed in the latest 12 months vs the 12 months before?

Usage:  python -m src.analysis.q5_monitoring
Outputs: reports/figures/q5_*.png and reports/analysis/q5_results.md
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.analysis import charts as ch
from src.analysis.data import add_rates, aggregate, query

OUT_MD = Path(__file__).resolve().parents[2] / "reports" / "analysis" / "q5_results.md"
PREV, CURR = ("2024-10", "2025-09"), ("2025-10", "2026-09")
MONTHS = ["Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep"]


def window_col(df: pd.DataFrame) -> pd.Series:
    return np.where(df.year_month <= PREV[1], "prev", "curr")


def main() -> None:
    where = f"is_active_brand = 1 AND year_month BETWEEN '{PREV[0]}' AND '{CURR[1]}'"
    monthly = aggregate(["year_month", "month"], where=where)
    canc = aggregate(["year_month", "cancellation_code"], where=where + " AND is_cancelled = 1")
    airports = aggregate(["year_month", "origin"], where=where)
    brands = aggregate(["year_month", "brand_name"], where=where)
    cols = ["flights", "completed", "on_time", "cancelled", "diverted", "late_3h", "claims"]
    md = ["# Q5 results (generated)", "",
          f"Comparing the latest 12 months ({CURR[0]} to {CURR[1]}) with the 12 months before "
          f"({PREV[0]} to {PREV[1]}). Active brands only.", ""]

    # ---- totals and where the increase came from
    monthly["window"] = window_col(monthly)
    tot = add_rates(monthly.groupby("window")[cols].sum()).loc[["prev", "curr"]]
    d = tot.loc["curr"] - tot.loc["prev"]
    md += ["## Overall change", "",
           tot[["flights", "on_time_pct", "cancelled_pct", "diverted_pct", "late_3h_pct", "claim_pct"]]
           .assign(flights=lambda t_: t_.flights.map("{:,.0f}".format))
           .rename(index={"prev": "Previous 12 months", "curr": "Latest 12 months"})
           .rename(columns={"flights": "Flights", "on_time_pct": "On-time %", "cancelled_pct": "Cancelled %",
                            "diverted_pct": "Diverted %", "late_3h_pct": "3h+ late %", "claim_pct": "Claim %"})
           .round(2).to_markdown(), "",
           f"Claim rate change: **{d.claim_pct:+.2f} pp**, of which cancellations {d.cancelled_pct:+.2f} pp, "
           f"3h+ delays {d.late_3h_pct:+.2f} pp, diversions {d.diverted_pct:+.2f} pp. "
           f"**Cancellations explain {100 * d.cancelled_pct / d.claim_pct:.0f}% of the increase.**", ""]

    # ---- headline: claim rate per 12-month window, split by claim type (the three types never overlap)
    yr = aggregate(["year_month"], where="is_active_brand = 1 AND year_month >= '2023-10'")
    yr["window"] = pd.cut(yr.year_month.str[:4].astype(int) * 100 + yr.year_month.str[5:].astype(int),
                          bins=[202309, 202409, 202509, 202609],
                          labels=["Oct 2023 –\nSep 2024", "Oct 2024 –\nSep 2025", "Oct 2025 –\nSep 2026"])
    w = add_rates(yr.groupby("window", observed=True)[cols].sum())
    assert abs((w.cancelled + w.late_3h + w.diverted - w.claims).abs().max()) < 0.001 * w.claims.max()
    parts = [("cancelled_pct", "Cancelled", 0), ("late_3h_pct", "Arrived 3+ hours late", 1),
             ("diverted_pct", "Diverted", 2)]
    fig, ax = ch.new_figure(7.5, 4.2)
    x = np.arange(len(w))
    bottom = np.zeros(len(w))
    for col, name, ci in parts:
        ax.bar(x, w[col], bottom=bottom, width=0.55, color=ch.SERIES[ci], label=name, edgecolor="white",
               linewidth=2)
        for xi, (b, v) in enumerate(zip(bottom, w[col])):
            if v > 0.5:
                ax.text(xi, b + v / 2, f"{v:.1f}%", ha="center", va="center", fontsize=8.5, color="white")
        bottom += w[col].to_numpy()
    for xi, tot_ in enumerate(bottom):
        ax.text(xi, tot_ + 0.06, f"{tot_:.1f}%", ha="center", fontsize=10, fontweight="bold", color=ch.INK)
    ax.set_xticks(x, list(w.index))
    ax.set_ylim(0, bottom.max() * 1.18)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", ncols=3, bbox_to_anchor=(0, -0.14))
    growth = 100 * (bottom[-1] / bottom[-2] - 1)
    ax.set_title(f"Claims are rising: {bottom[-1]:.1f}% of flights in the latest year, "
                 f"{growth:.0f}% more than the year before")
    ch.subtitle(ax, "Share of flights that would trigger a claim, by type. Airlines still flying in Sep 2026")
    ch.save(fig, "q5_claim_trend")
    md += ["## Claim rate by 12-month window", "", "![Claim trend](../figures/q5_claim_trend.png)", "",
           w[["flights", "cancelled_pct", "late_3h_pct", "diverted_pct", "claim_pct"]]
           .assign(flights=lambda t_: t_.flights.map("{:,.0f}".format))
           .rename(index=lambda s: s.replace("\n", " ")).round(2).to_markdown(), ""]

    # ---- month by month
    mm = add_rates(monthly.groupby(["window", "month"], as_index=False)[cols].sum())
    piv = mm.pivot(index="month", columns="window", values="claim_pct").reindex(
        [10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9])
    cpiv = mm.pivot(index="month", columns="window", values="cancelled_pct").reindex(piv.index)
    fig, ax = ch.new_figure(8.5, 4.2)
    x = np.arange(12)
    ax.plot(x, piv["prev"], color=ch.SERIES[0], marker="o", markersize=4, label="Oct 2024 - Sep 2025")
    ax.plot(x, piv["curr"], color=ch.SERIES[1], marker="o", markersize=4, label="Oct 2025 - Sep 2026")
    for lab, s in [("prev", piv["prev"]), ("curr", piv["curr"])]:
        ax.annotate(f"{s.iloc[-1]:.1f}%", (11, s.iloc[-1]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=8.5, color=ch.INK_2)
    ax.set_xticks(x, MONTHS)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Claim rate (%)")
    ax.legend(loc="upper right")
    change = (piv["curr"] - piv["prev"]).set_axis(MONTHS)
    n_worse, lead = int((change > 0).sum()), ", ".join(change.sort_values(ascending=False).index[:3])
    ax.set_title(f"The latest year was riskier in {n_worse} of 12 months, led by {lead}")
    ch.subtitle(ax, "Monthly claim rate, latest 12 months vs the 12 months before")
    ch.save(fig, "q5_monthly_vs_prior_year")
    tab = pd.DataFrame({"Claim % prev": piv["prev"], "Claim % latest": piv["curr"],
                        "Change pp": piv["curr"] - piv["prev"],
                        "Cancelled % prev": cpiv["prev"], "Cancelled % latest": cpiv["curr"]})
    tab.index = MONTHS
    md += ["## Month by month", "", "![Monthly vs prior year](../figures/q5_monthly_vs_prior_year.png)", "",
           tab.round(2).to_markdown(), ""]
    worse = int((tab["Change pp"] > 0).sum())

    # ---- cancellation reasons in the spike months
    canc["window"] = window_col(canc)
    cr = canc.pivot_table(index="year_month", columns="cancellation_code", values="flights", aggfunc="sum").fillna(0)
    flights_m = monthly.set_index("year_month").flights
    cr_pct = 100 * cr.div(flights_m, axis=0)
    cr_pct.columns = [{"A": "Carrier %", "B": "Weather %", "C": "NAS %", "D": "Security %"}[c] for c in cr_pct.columns]
    md += ["## Cancellations by reason (% of scheduled flights), latest 12 months", "",
           cr_pct.loc[cr_pct.index >= CURR[0]].round(2).to_markdown(), "",
           "Same months one year earlier:", "", cr_pct.loc[cr_pct.index <= PREV[1]].round(2).to_markdown(), ""]

    # ---- airports
    airports["window"] = window_col(airports)
    ap = add_rates(airports.groupby(["origin", "window"], as_index=False)[cols].sum())
    ap = ap.pivot(index="origin", columns="window", values=["flights", "claim_pct"])
    ap = ap[(ap[("flights", "prev")] >= 60_000) & (ap[("flights", "curr")] >= 60_000)]
    ap_tab = pd.DataFrame({"Flights (latest)": ap[("flights", "curr")].astype(int),
                           "Claim % prev": ap[("claim_pct", "prev")], "Claim % latest": ap[("claim_pct", "curr")]})
    ap_tab["Change pp"] = ap_tab["Claim % latest"] - ap_tab["Claim % prev"]
    ap_tab = ap_tab.sort_values("Change pp", ascending=False)
    md += [f"## Airports ({len(ap_tab)} with 60k+ departures in both windows)", "",
           f"Claim rate rose at **{int((ap_tab['Change pp'] > 0).sum())} of {len(ap_tab)}** airports.", "",
           "**Largest increases**", "", ap_tab.head(10).round(2).to_markdown(), "",
           "**Smallest increases / decreases**", "", ap_tab.tail(5).round(2).to_markdown(), ""]
    top = ap_tab.head(12).iloc[::-1]
    city = {r.iata_code: str(r.city_name).split(",")[0]
            for r in query("SELECT iata_code, city_name FROM core.dim_airport").itertuples()}
    fig, ax = ch.new_figure(8, 4.6)
    y = np.arange(len(top))
    ax.hlines(y, top["Claim % prev"], top["Claim % latest"], color=ch.MUTED, linewidth=2)
    ax.scatter(top["Claim % prev"], y, color=ch.SERIES[0], s=40, zorder=3, label="Oct 2024 - Sep 2025",
               edgecolor="white", linewidth=2)
    ax.scatter(top["Claim % latest"], y, color=ch.SERIES[1], s=40, zorder=3, label="Oct 2025 - Sep 2026",
               edgecolor="white", linewidth=2)
    for yi, (_, r) in zip(y, top.iterrows()):
        ax.text(r["Claim % latest"] + 0.12, yi, f"+{r['Change pp']:.1f} points", va="center", fontsize=8.5,
                color=ch.INK_2)
    ax.set_yticks(y, [f"{c} {city.get(c, '')}".strip() for c in top.index])
    ax.grid(axis="y", visible=False)
    ax.set_xlim(right=top["Claim % latest"].max() + 1.2)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_xlabel("Share of departing flights with a claim")
    ax.legend(loc="upper left", ncols=2, bbox_to_anchor=(0, -0.13))
    lead = list(dict.fromkeys(city.get(c, c) for c in ap_tab.index[:4]))   # unique cities, in order
    ax.set_title("The biggest increases were at " + ", ".join(lead[:-1]) + " and " + lead[-1] + " airports")
    ch.subtitle(ax, "12 large airports (60k+ departures a year) with the biggest rise in claim rate")
    ch.save(fig, "q5_airport_movers")
    md += ["![Airport movers](../figures/q5_airport_movers.png)", ""]

    # ---- brands
    brands["window"] = window_col(brands)
    br = add_rates(brands.groupby(["brand_name", "window"], as_index=False)[cols].sum())
    br = br.pivot(index="brand_name", columns="window", values="claim_pct")
    br["Change pp"] = br["curr"] - br["prev"]
    md += ["## Brands", "", br.rename(columns={"prev": "Claim % prev", "curr": "Claim % latest"})
           .sort_values("Change pp", ascending=False).round(2).to_markdown(), ""]

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"\n[check] months worse than prior year: {worse} of 12")


if __name__ == "__main__":
    main()
