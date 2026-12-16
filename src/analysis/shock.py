"""When a bad year comes, do claims rise by the same points for every flight, or in proportion to each flight's risk?

It matters for the price rule. Price = expected claims / 0.60 leaves a margin in proportion to the price, so a cheap policy
has only a small buffer. If surprises add about the same number of claims to every flight, each price also needs the same
extra amount in dollars: a flat "shock charge".

Used by `recommendations.py`. The functions take flights that already have an expected claim rate (column `p`).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.analysis import charts as ch

GROUPS = 20


@dataclass
class ShockTest:
    """Expected and actual claims per 100 flights, for equal-sized groups from the safest to the riskiest flights."""
    groups: pd.DataFrame
    points: float          # actual minus expected, all flights together
    ratio: float           # actual divided by expected, all flights together
    error_flat: float      # typical miss if every group had risen by `points`
    error_share: float     # typical miss if every group had risen by `ratio`


def shape_of_rise(flights: pd.DataFrame, groups: int = GROUPS) -> ShockTest:
    """Compare the two explanations. `flights` needs the columns flights, claims and p (expected claim rate)."""
    df = flights.sort_values("p", kind="stable")
    # the middle of each row decides its group, so one big row can't push the last group out of range
    middle = (df.flights.cumsum() - df.flights / 2) / df.flights.sum()
    g = (df.assign(expected=df.p * df.flights, group=(middle * groups).astype(int))
         .groupby("group")[["flights", "claims", "expected"]].sum())
    points = 100 * (g.claims.sum() - g.expected.sum()) / g.flights.sum()
    ratio = g.claims.sum() / g.expected.sum()
    out = pd.DataFrame({"flights": g.flights, "expected": 100 * g.expected / g.flights, "actual": 100 * g.claims / g.flights})

    def typical_miss(guess: pd.Series) -> float:
        return float(np.sqrt(np.average((out.actual - guess) ** 2, weights=out.flights)))
    return ShockTest(out, points, ratio, typical_miss(out.expected + points), typical_miss(out.expected * ratio))


def flat_charge(flights: np.ndarray, claims: np.ndarray, exact_price: np.ndarray, payout: float, loss_ratio: float) -> float:
    """Dollars to add to every policy so that these claims use up exactly the target share of the money collected."""
    needed = np.sum(claims) * payout / loss_ratio
    return float((needed - np.sum(flights * exact_price)) / np.sum(flights))


def nearest_99(amount: float) -> float:
    """Closest retail price ending in .99 (minimum $0.99)."""
    return max(0.99, round(amount + 0.01) - 0.01)


def shock_chart(test: ShockTest) -> None:
    """Actual claims by risk group, against a flat and a proportional rise."""
    if test.error_flat * 2 > test.error_share:
        raise ValueError("the chart title no longer matches the data")
    g = test.groups
    fig, ax = ch.new_figure(8, 4.2)
    ax.plot(g.expected, g.expected, color=ch.MUTED, linewidth=2, label="What the prices expected")
    ax.plot(g.expected, g.expected + test.points, color=ch.SERIES[0], linewidth=2,
            label=f"If every flight rises by {test.points:.1f} points")
    ax.plot(g.expected, g.expected * test.ratio, color=ch.INK_2, linewidth=1.5, linestyle=(0, (4, 3)),
            label=f"If every flight rises by {100 * (test.ratio - 1):.0f}%")
    ax.scatter(g.expected, g.actual, s=46, color=ch.SERIES[1], edgecolor="white", linewidth=1.5, zorder=4,
               label="What happened (each dot is 5% of flights)")
    ax.set_xlabel("Expected claims per 100 flights (safest flights on the left)")
    ax.set_ylabel("Claims per 100 flights")
    ax.set_xlim(0, g.expected.max() * 1.05)
    ax.set_ylim(0, (g.expected * test.ratio).max() * 1.08)
    ax.legend(loc="upper left")
    ax.set_title("The bad year added about the same number of claims to every flight")
    ch.subtitle(ax, "Safe and risky flights rose by about 1 claim per 100, so the cheapest price was hit hardest. Oct 2025 – Sep 2026")
    ch.save(fig, "q4_flat_shock")
