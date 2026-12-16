"""Write the one-page risk report for one month: reports/monthly/risk_report_YYYY-MM.md and .pdf.

Usage:  python -m src.pipeline.monthly_report 2026-09

Reads the same views as the Power BI dashboard, so both always show the same numbers. One policy per flight, airlines
still flying, prices from mart.price_tier. The report only warns: it never changes a price.

Watch list rule: an airline or busy airport is listed when it lost money in the month (claims cost more than customers
paid). Busy airport = one of the 40 with its own price; single routes have too few flights a month to judge.
"""
from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.analysis import charts as ch
from src.pipeline.db import ROOT, connect
from src.pipeline.months import parse_month
from src.pipeline.pdf import markdown_to_pdf

log = logging.getLogger(__name__)
OUT_DIR = ROOT / "reports" / "monthly"
MAX_AIRPORTS = 6             # keeps the report on one page in a very bad month
COUNTS = ["flights", "claims", "cancelled", "very_late", "diverted", "expected", "collected", "paid"]
CAUSES = {"cancelled": "cancelled flights", "very_late": "delays of 3+ hours", "diverted": "diverted flights"}

# Grain: month x airline x departure airport. Same joins as the dashboard.
SQL = """
SELECT CONVERT(char(7), f.month_start, 120) AS month, a.airline_short AS airline, p.airport_label AS airport,
       CASE WHEN g.origin_group_id IS NULL THEN 0 ELSE 1 END AS is_busy,
       SUM(f.flights) AS flights, SUM(f.claims) AS claims, SUM(f.cancelled_flights) AS cancelled,
       SUM(f.very_late_flights) AS very_late, SUM(f.diverted_flights) AS diverted,
       SUM(CAST(f.flights * t.expected_claim_rate AS float)) AS expected,
       SUM(CAST(f.flights * t.price_usd AS float)) AS collected, SUM(CAST(f.claims * t.payout_usd AS float)) AS paid
FROM mart.pbi_flights f
JOIN mart.pbi_airline a ON a.airline_id = f.airline_id AND a.is_still_flying = 'Yes'
JOIN mart.pbi_airport p ON p.airport_id = f.airport_id
JOIN mart.price_tier t ON t.tier_id = f.tier_id
LEFT JOIN (SELECT DISTINCT origin_group_id FROM mart.price_list WHERE origin_group_id > 0) g
       ON g.origin_group_id = f.airport_id
GROUP BY f.month_start, a.airline_short, p.airport_label, CASE WHEN g.origin_group_id IS NULL THEN 0 ELSE 1 END
"""
TESTS_SQL = """
SELECT d.test_name, d.severity, d.passed
FROM ops.dq_results d
WHERE d.run_id = (SELECT MAX(run_id) FROM ops.load_log WHERE load_month = ? AND status = 'succeeded')
"""


@dataclass
class Prices:
    """What the prices in mart.price_tier were built on."""
    usd: list[float]
    first_month: str
    last_month: str
    target: float            # what we plan to keep of every $100


def with_rates(sums: pd.DataFrame) -> pd.DataFrame:
    """Per 100 flights, and money kept, from summed counts."""
    r = sums.copy()
    for col in ["claims", "cancelled", "very_late", "diverted", "expected"]:
        r[f"{col}_rate"] = 100 * r[col] / r.flights
    r["kept"] = r.collected - r.paid
    r["kept_per_100"] = 100 * r.kept / r.collected
    return r


def usd(x: float) -> str:
    sign, x = ("-" if x < 0 else ""), abs(x)
    if x < 1000:
        return f"{sign}${x:.0f}"
    return f"{sign}${x / 1e6:.1f}M" if x >= 999_500 else f"{sign}${x / 1e3:,.0f}K"


def dollars(x: float) -> str:
    return f"{'-' if round(x) < 0 else ''}${abs(round(x)):.0f}"


def name(month: str) -> str:
    return pd.Period(month, "M").strftime("%B %Y")


def headline(m: pd.Series, month: str, target: float) -> str:
    if m.kept < 0:
        verdict = f"{name(month)} lost money."
        money = f"We would have paid out {usd(-m.kept)} more than we collected."
    elif m.kept_per_100 < target:
        verdict = f"{name(month)} made money, but less than planned."
        money = f"We would have kept **{dollars(m.kept_per_100)} of every $100** collected, and the target is ${target:.0f}."
    else:
        verdict = f"{name(month)} reached the target."
        money = f"We would have kept **{dollars(m.kept_per_100)} of every $100** collected, and the target is ${target:.0f}."
    actual, expected = round(m.claims_rate, 1), round(m.expected_rate, 1)
    claims = (f"There were {actual:.1f} claims per 100 flights, as the prices expected." if actual == expected else
              f"There were {actual:.1f} claims per 100 flights, and the prices expected {expected:.1f}.")
    return f"**{verdict}** {money} {claims}"


def compared_with_last_year(m: pd.Series, before: pd.Series, month_before: str) -> str:
    """One sentence: how claims changed, and which kind of claim explains most of it."""
    change = m.claims_rate - before.claims_rate
    if abs(change) < 0.1:
        return f"Claims were about the same as in {name(month_before)}."
    parts = pd.Series({k: m[f"{k}_rate"] - before[f"{k}_rate"] for k in CAUSES}) / change      # shares, they add up to 1
    cause, share = parts.idxmax(), parts.max()
    size = "Most" if share >= 0.6 else "The biggest part"
    direction = "rise" if change > 0 else "fall"
    return (f"Claims {'rose' if change > 0 else 'fell'} from {before.claims_rate:.1f} to {m.claims_rate:.1f} per 100 flights "
            f"compared with {name(month_before)}. {size} of the {direction} came from {CAUSES[cause]}.")


def key_numbers(months: pd.DataFrame, shown: list[str], prices: Prices) -> str:
    """This month, the month before and the same month last year."""
    rows = [("Flights", "flights", "{:,.0f}".format, False), ("Claims per 100 flights", "claims_rate", "{:.1f}".format, False),
            ("Claims the prices expected", "expected_rate", "{:.1f}".format, True),
            ("Cancelled per 100 flights", "cancelled_rate", "{:.1f}".format, False),
            ("3+ hours late per 100 flights", "very_late_rate", "{:.1f}".format, False),
            ("Kept of every $100", "kept_per_100", dollars, True), ("Money kept", "kept", usd, True)]
    out = {"": [r[0] for r in rows]}
    for month in shown:
        out[name(month)] = ["–" if needs_prices and month <= prices.last_month else show(months.at[month, col])
                            for _, col, show, needs_prices in rows]
    table = pd.DataFrame(out).to_markdown(index=False, disable_numparse=True)
    if min(shown) <= prices.last_month:
        table += ("\n\n*\"–\" = our prices were built from this month, so it can't be used to test them.*")
    return table


def losses(data: pd.DataFrame, by: str, month: str, window: list[str]) -> pd.DataFrame:
    """Airlines or airports that lost money in the month, biggest loss first, and how often that happened lately."""
    g = with_rates(data[data.month.isin(window)].groupby([by, "month"])[COUNTS].sum()).reset_index()
    often = (g.kept < 0).groupby(g[by]).sum()
    now = g[(g.month == month) & (g.kept < 0)].sort_values("kept").set_index(by)
    return now.assign(often=often.reindex(now.index))


def watch_list(airlines: pd.DataFrame, airports: pd.DataFrame, n_airlines: int, n_airports: int, n_months: int) -> list[str]:
    if airlines.empty and airports.empty:
        return ["No airline and no busy airport lost money this month."]
    lines = [f"**{len(airports)} of the {n_airports} busiest airports and {len(airlines)} of {n_airlines} airlines lost money**: "
             "claims cost more than customers paid.", ""]
    if not airports.empty:
        top = airports.head(MAX_AIRPORTS)
        if len(airports) > len(top):
            lines += [f"The {len(top)} airports with the biggest losses:", ""]
        table = pd.DataFrame({"Airport": top.index, "Expected claims*": top.expected_rate.map("{:.1f}".format).to_numpy(),
                              "Actual claims*": top.claims_rate.map("{:.1f}".format).to_numpy(),
                              "Money lost": (-top.kept).map(usd).to_numpy(),
                              "Months with a loss": [f"{int(n)} of the last {n_months}" for n in top.often]})
        lines += [table.to_markdown(index=False, disable_numparse=True), "", "*\\*Per 100 flights.*", ""]
    if not airlines.empty:
        lines += ["**Airlines (money lost, months with a loss):** " + ", ".join(
            f"{i} ({usd(-r.kept)}, {int(r.often)} of the last {n_months})" for i, r in airlines.iterrows()) + ".", ""]
    often = pd.concat([airports, airlines]).sort_values("often", ascending=False).iloc[0]
    if n_months >= 6 and often.often >= n_months / 3:
        lines += [f"**Look first at {often.name}:** it lost money in {int(often.often)} of the last {n_months} months, so this "
                  "is more than one bad month."]
    return lines


def chart(months: pd.DataFrame, window: list[str], month: str) -> Path:
    r = months.loc[window]
    over = int((r.claims_rate.round(1) > r.expected_rate.round(1)).sum())
    fig, ax = ch.new_figure(8, 2.7)
    x = np.arange(len(r))
    for col, color, label in [("expected_rate", ch.SERIES[0], "Claims the prices expected"),
                              ("claims_rate", ch.SERIES[1], "Claims that happened")]:
        ax.plot(x, r[col], color=color, label=label, marker="o", markersize=4.5)
    last = r.iloc[-1]
    if abs(last.claims_rate - last.expected_rate) >= 0.35:                 # otherwise the two labels would overlap
        for v in (last.expected_rate, last.claims_rate):
            ax.annotate(f"{v:.1f}", (x[-1], v), xytext=(8, 0), textcoords="offset points", va="center", fontsize=9)
    ax.set_xticks(x, [pd.Period(m, "M").strftime("%b\n%Y" if i == 0 or m.endswith("-01") else "%b") for i, m in enumerate(window)])
    ax.set_ylim(0, max(r.claims_rate.max(), r.expected_rate.max()) * 1.28)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", ncol=2)
    ax.set_title(f"More claims than expected in {over} of the last {len(r)} months" if len(r) > 1 else "Claims this month")
    ch.subtitle(ax, "Claims per 100 flights. Where orange is above blue, we keep less than planned")
    return ch.save(fig, f"risk_report_{month}", OUT_DIR)


def data_checks(tests: pd.DataFrame) -> str:
    failed = tests[~tests.passed.astype(bool)]
    if tests.empty:
        return "No check results were found for this month."
    if failed.empty:
        return f"All {len(tests)} data checks passed."
    names = ", ".join(failed.test_name.str.replace("_", " "))
    return f"{len(tests) - len(failed)} of {len(tests)} data checks passed. Small warnings, not serious: {names}."


def write_report(month: str) -> Path:
    year, number = parse_month(month)
    month = f"{year}-{number:02d}"
    with connect() as conn:
        cur = conn.cursor()
        tiers = cur.execute("SELECT price_usd, priced_from, priced_to, target_loss_ratio FROM mart.price_tier "
                            "ORDER BY tier_id").fetchall()
        rows = cur.execute(SQL)
        data = pd.DataFrame.from_records(rows.fetchall(), columns=[c[0] for c in rows.description])
        checks = cur.execute(TESTS_SQL, month)
        tests = pd.DataFrame.from_records(checks.fetchall(), columns=[c[0] for c in checks.description])
    prices = Prices([float(t.price_usd) for t in tiers], tiers[0].priced_from, tiers[0].priced_to,
                    100 * (1 - float(tiers[0].target_loss_ratio)))
    if month not in set(data.month):
        raise ValueError(f"{month} is not loaded")
    if month <= prices.last_month:
        raise ValueError(f"the prices were built on {prices.first_month} to {prices.last_month}, so {month} can't test them")

    months = with_rates(data.groupby("month")[COUNTS].sum())
    window = [m for m in months.index if prices.last_month < m <= month][-12:]
    m = months.loc[month]
    previous, last_year = (str(pd.Period(month, "M") - n) for n in (1, 12))
    shown = [x for x in (month, previous, last_year) if x in months.index]
    busy = data[data.is_busy == 1]
    airlines, airports = losses(data, "airline", month, window), losses(busy, "airport", month, window)
    chart(months, window, month)

    md = [f"# Monthly risk report: {name(month)}", "", headline(m, month, prices.target), "", "## Key numbers", "",
          key_numbers(months, shown, prices), ""]
    if last_year in months.index:
        md += [compared_with_last_year(m, months.loc[last_year], last_year), ""]
    md += [f"![Claims that happened and claims the prices expected](risk_report_{month}.png)", "", "## Watch list", "",
           *watch_list(airlines, airports, data[data.month == month].airline.nunique(),
                       busy[busy.month == month].airport.nunique(), len(window)), "",
           "## Data checks", "", data_checks(tests), "", "---",
           f"*One policy per flight, airlines still flying, before running costs. Prices: "
           f"{', '.join(f'${p:.2f}' for p in prices.usd)}, based on claims from {name(prices.first_month)} to "
           f"{name(prices.last_month)}. This report never changes a price: "
           "people decide. Source: US Bureau of Transportation Statistics.*", ""]
    out = OUT_DIR / f"risk_report_{month}.md"
    out.write_text("\n".join(md), encoding="utf-8")
    return markdown_to_pdf(out)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("month", help="YYYY-MM")
    write_report(parser.parse_args().month)
