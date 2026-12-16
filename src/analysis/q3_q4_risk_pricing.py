"""Q3 (risk drivers) and Q4 (pricing tiers with back-test).

Usage:  python -m src.analysis.q3_q4_risk_pricing
Outputs: reports/figures/q3_*.png, q4_*.png and reports/analysis/q3_q4_results.md

Method
------
* Training window: Oct 2023 - Sep 2025 (24 months, every calendar month twice).
  Test window: Oct 2025 - Sep 2026 (12 months the model never sees).
* Scope: brands still flying in the latest month (Spirit and Hawaiian excluded: they can't be priced).
* Model: binomial GLM (logistic regression) on aggregated cells. Each cell = one combination of the factors,
  with its number of flights and claims. This gives exactly the same estimates as fitting on 17M individual
  flights, at a fraction of the cost.
* Factor importance: how much worse the model fits (deviance increase) when that factor is removed.
* Two models, two jobs. Q3 tests seven factors to see which ones matter. All prices (Q4, dashboard, memo) come from a
  second model with only the four factors that matter: month, departure time, airline and departure airport.
* Pricing: predicted claim probability per cell -> 4 tiers by flight-weighted quantiles (50/30/15/5%) ->
  premium = tier's expected payout / target loss ratio. Back-test: price the test year with these tiers.
"""
from __future__ import annotations

import calendar
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from dotenv import load_dotenv

from src.analysis import charts as ch
from src.analysis.data import query
from src.analysis.q3_plain import plain_q3

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
OUT_MD = ROOT / "reports" / "analysis" / "q3_q4_results.md"
PAYOUT = float(os.getenv("PAYOUT_USD", "100"))
LOSS_RATIO = float(os.getenv("TARGET_LOSS_RATIO", "0.60"))
TRAIN = ("2023-10", "2025-09")
TEST = ("2025-10", "2026-09")
TOP_ORIGINS = 40
FACTORS = ["brand_code", "is_partner_operated", "dep_band", "month", "day_name", "origin_grp", "distance_band"]
PRICE_FACTORS = ["brand_code", "dep_band", "month", "origin_grp"]     # the only factors used for prices, everywhere
FACTOR_LABELS = {"brand_code": "Brand", "is_partner_operated": "Partner-operated", "dep_band": "Departure time",
                 "month": "Month", "day_name": "Day of week", "origin_grp": "Origin airport",
                 "distance_band": "Distance"}
BASE = {"brand_code": "WN", "is_partner_operated": 0, "dep_band": "Morning 09-11", "month": 10,
        "day_name": "Wednesday", "origin_grp": "Other", "distance_band": "Medium (500-1499 mi)"}
TIER_SHARES = [0.50, 0.30, 0.15, 0.05]
TIER_NAMES = ["A (low)", "B", "C", "D (high)"]


# ---------------------------------------------------------------- data
def load_cells() -> pd.DataFrame:
    top = query(f"""
        SELECT TOP {TOP_ORIGINS} origin, COUNT_BIG(*) AS flights FROM mart.v_flights_enriched
        WHERE is_active_brand = 1 AND year_month BETWEEN '{TRAIN[0]}' AND '{TRAIN[1]}'
        GROUP BY origin ORDER BY flights DESC""")
    in_list = ", ".join(f"'{o}'" for o in top.origin)
    sql = f"""
        SELECT CASE WHEN year_month <= '{TRAIN[1]}' THEN 'train' ELSE 'test' END AS period,
               brand_code, CAST(is_partner_operated AS int) AS is_partner_operated, dep_band, [month], day_name,
               CASE WHEN origin IN ({in_list}) THEN origin ELSE 'Other' END AS origin_grp, distance_band,
               COUNT_BIG(*) AS flights, SUM(CAST(is_claim AS int)) AS claims
        FROM mart.v_flights_enriched
        WHERE is_active_brand = 1 AND year_month BETWEEN '{TRAIN[0]}' AND '{TEST[1]}'
        GROUP BY CASE WHEN year_month <= '{TRAIN[1]}' THEN 'train' ELSE 'test' END,
                 brand_code, CAST(is_partner_operated AS int), dep_band, [month], day_name,
                 CASE WHEN origin IN ({in_list}) THEN origin ELSE 'Other' END, distance_band"""
    cells = query(sql)
    cells["month"] = cells["month"].astype(int)
    return cells


def design(df: pd.DataFrame, factors: list[str], columns: pd.Index | None = None) -> pd.DataFrame:
    """Dummy-encode factors with a fixed reference level (BASE) so effects read as 'vs baseline'."""
    parts = []
    for f in factors:
        cat = pd.Categorical(df[f].astype(str),
                             categories=[str(BASE[f])] + sorted({str(v) for v in df[f]} - {str(BASE[f])}))
        parts.append(pd.get_dummies(cat, prefix=f, drop_first=True, dtype=float).set_index(df.index))
    X = sm.add_constant(pd.concat(parts, axis=1), has_constant="add")
    if columns is not None:
        X = X.reindex(columns=columns, fill_value=0.0)
    return X


def fit(train: pd.DataFrame, factors: list[str]):
    X = design(train, factors)
    y = np.column_stack([train.claims, train.flights - train.claims])
    return sm.GLM(y, X, family=sm.families.Binomial()).fit(), X.columns


def weighted_auc(p: np.ndarray, claims: np.ndarray, flights: np.ndarray) -> float:
    """AUC on aggregated cells (each cell contributes `claims` positives and `flights - claims` negatives)."""
    order = np.argsort(p)
    p, pos, neg = p[order], claims[order].astype(float), (flights - claims)[order].astype(float)
    # group ties
    df = pd.DataFrame({"p": p, "pos": pos, "neg": neg}).groupby("p", sort=True).sum()
    neg_below = df.neg.cumsum() - df.neg
    auc = (df.pos * (neg_below + 0.5 * df.neg)).sum() / (df.pos.sum() * df.neg.sum())
    return float(auc)


def price(rate: float) -> float:
    """Premium rounded up to a retail price ending in .99 (minimum $0.99)."""
    raw = rate * PAYOUT / LOSS_RATIO
    return max(0.99, math.ceil(raw) - 0.01)


# ---------------------------------------------------------------- main
def main() -> None:
    cells = load_cells()
    train = cells[cells.period == "train"].reset_index(drop=True)
    test = cells[cells.period == "test"].reset_index(drop=True)
    md = ["# Q3 & Q4 results (generated)", "",
          f"Training: {TRAIN[0]} to {TRAIN[1]}, {train.flights.sum():,} flights, claim rate "
          f"{100 * train.claims.sum() / train.flights.sum():.2f}%. "
          f"Test: {TEST[0]} to {TEST[1]}, {test.flights.sum():,} flights, claim rate "
          f"{100 * test.claims.sum() / test.flights.sum():.2f}%. "
          f"Active brands only; {TOP_ORIGINS} busiest origins individually, the rest as 'Other'. "
          f"{len(train):,} training cells.", ""]

    # ---------------- Q3: full model + importance
    full, cols = fit(train, FACTORS)
    imp = []
    for f in FACTORS:
        reduced, _ = fit(train, [g for g in FACTORS if g != f])
        imp.append({"factor": FACTOR_LABELS[f], "deviance_increase": reduced.deviance - full.deviance,
                    "levels": train[f].nunique()})
    imp = pd.DataFrame(imp).sort_values("deviance_increase", ascending=False)
    imp["share_%"] = 100 * imp.deviance_increase / imp.deviance_increase.sum()

    md += ["## Q3. What drives claim risk?", ""]
    md += plain_q3(full, design(train, FACTORS, cols), train)
    md += ["### Technical detail (for analysts)", "",
           "Factor importance: increase in model deviance when each factor is removed and the model refitted.", "",
           imp.rename(columns={"factor": "Factor", "deviance_increase": "Deviance increase if removed",
                               "levels": "Levels", "share_%": "Share %"}).round(1).to_markdown(index=False), "",
           "Relative risk (odds ratio vs baseline: Southwest, own aircraft, Wednesday, October, 09-11 departure, "
           "'Other' airport, medium distance), other factors held constant:", ""]

    params, ci = full.params, full.conf_int()
    rows = []
    for name in params.index[1:]:
        factor = next(f for f in FACTORS if name.startswith(f + "_"))
        rows.append({"factor": FACTOR_LABELS[factor], "level": name[len(factor) + 1:],
                     "odds_ratio": math.exp(params[name]),
                     "ci_low": math.exp(ci.loc[name, 0]), "ci_high": math.exp(ci.loc[name, 1])})
    effects = pd.DataFrame(rows)
    for f in ["Departure time", "Month", "Brand", "Day of week", "Distance", "Partner-operated"]:
        e = effects[effects.factor == f].sort_values("odds_ratio")
        md += [f"**{f}** (baseline = 1.00)", "", e[["level", "odds_ratio", "ci_low", "ci_high"]]
               .rename(columns={"level": "Level", "odds_ratio": "Odds ratio", "ci_low": "95% CI low",
                                "ci_high": "95% CI high"}).round(2).to_markdown(index=False), ""]
    ap = effects[effects.factor == "Origin airport"].sort_values("odds_ratio")
    md += ["**Origin airport** (vs all other airports), 5 lowest and 5 highest:", "",
           pd.concat([ap.head(5), ap.tail(5)])[["level", "odds_ratio", "ci_low", "ci_high"]]
           .rename(columns={"level": "Airport", "odds_ratio": "Odds ratio", "ci_low": "95% CI low",
                            "ci_high": "95% CI high"}).round(2).to_markdown(index=False), ""]

    # pricing model: four factors. One row per combination, so a combination can never be split over two tiers
    combos = train.groupby(PRICE_FACTORS, as_index=False)[["flights", "claims"]].sum()
    pricing, price_cols = fit(combos, PRICE_FACTORS)

    def add_expected(df: pd.DataFrame) -> pd.DataFrame:
        keys = df[PRICE_FACTORS].drop_duplicates()
        keys = keys.assign(p=np.asarray(pricing.predict(design(keys, PRICE_FACTORS, price_cols))))
        return df.merge(keys, on=PRICE_FACTORS, validate="many_to_one")

    train["p7"], test["p7"] = full.fittedvalues, full.predict(design(test, FACTORS, cols))
    train, test = add_expected(train), add_expected(test)

    # model quality on the unseen test year
    auc_test7 = weighted_auc(test.p7.to_numpy(), test.claims.to_numpy(), test.flights.to_numpy())
    auc_train = weighted_auc(train.p.to_numpy(), train.claims.to_numpy(), train.flights.to_numpy())
    auc_test = weighted_auc(test.p.to_numpy(), test.claims.to_numpy(), test.flights.to_numpy())
    pred_rate = (test.p * test.flights).sum() / test.flights.sum()
    actual_rate = test.claims.sum() / test.flights.sum()
    md += ["### Model quality", "",
           "All prices use the **pricing model**: month, departure time, airline and departure airport. Day of week, distance "
           "and partner airline were tested above and left out.", "",
           f"- AUC (ability to rank risky flights above safe ones; 0.5 = random, 1 = perfect): "
           f"training {auc_train:.3f}, **test {auc_test:.3f}**. With all seven factors it would be {auc_test7:.3f}.",
           f"- Test year: predicted claim rate {100 * pred_rate:.2f}% vs actual **{100 * actual_rate:.2f}%** "
           f"(actual/predicted = {actual_rate / pred_rate:.2f}). The model still puts flights in the right order, but the overall level of risk "
           f"rose after the training window, see Q4.", ""]

    # ---------------- Q4: tiers
    train_sorted = train.sort_values("p").reset_index(drop=True)
    cum = train_sorted.flights.cumsum() / train_sorted.flights.sum()
    cuts = [float(train_sorted.p[cum >= s].iloc[0]) for s in np.cumsum(TIER_SHARES)[:-1]]

    def tier_of(p: pd.Series) -> pd.Series:
        return pd.cut(p, bins=[-np.inf, *cuts, np.inf], labels=TIER_NAMES)

    train["tier"], test["tier"] = tier_of(train.p), tier_of(test.p)
    tr = train.groupby("tier", observed=True).agg(flights=("flights", "sum"), claims=("claims", "sum"))
    tr["train_claim_pct"] = 100 * tr.claims / tr.flights
    tr["premium"] = [price(r / 100) for r in tr.train_claim_pct]
    te = test.groupby("tier", observed=True).agg(test_flights=("flights", "sum"), test_claims=("claims", "sum"))
    t = tr.join(te)
    t["share_of_flights_%"] = 100 * t.flights / t.flights.sum()
    t["test_claim_pct"] = 100 * t.test_claims / t.test_flights
    t["test_premiums"] = t.test_flights * t.premium
    t["test_payouts"] = t.test_claims * PAYOUT
    t["test_loss_ratio_%"] = 100 * t.test_payouts / t.test_premiums
    flat_rate = train.claims.sum() / train.flights.sum()
    flat_price = price(flat_rate)
    flat_lr = 100 * test.claims.sum() * PAYOUT / (test.flights.sum() * flat_price)
    tier_lr = 100 * t.test_payouts.sum() / t.test_premiums.sum()
    # same totals at exact (unrounded) prices, to separate the effect of tiers from the effect of rounding
    flat_lr_exact = 100 * test.claims.sum() / (test.flights.sum() * flat_rate / LOSS_RATIO)
    tier_lr_exact = 100 * t.test_claims.sum() / (t.test_flights * t.train_claim_pct / 100 / LOSS_RATIO).sum()

    # trend: claim rate by 12-month window
    windows = query("""
        SELECT CASE WHEN year_month BETWEEN '2023-10' AND '2024-09' THEN 'Oct23-Sep24'
                    WHEN year_month BETWEEN '2024-10' AND '2025-09' THEN 'Oct24-Sep25'
                    WHEN year_month BETWEEN '2025-10' AND '2026-09' THEN 'Oct25-Sep26' END AS window,
               COUNT_BIG(*) AS flights, SUM(CAST(is_claim AS int)) AS claims
        FROM mart.v_flights_enriched WHERE is_active_brand = 1 AND year_month >= '2023-10'
        GROUP BY CASE WHEN year_month BETWEEN '2023-10' AND '2024-09' THEN 'Oct23-Sep24'
                      WHEN year_month BETWEEN '2024-10' AND '2025-09' THEN 'Oct24-Sep25'
                      WHEN year_month BETWEEN '2025-10' AND '2026-09' THEN 'Oct25-Sep26' END""")
    windows = windows.sort_values("window").assign(claim_pct=lambda d: 100 * d.claims / d.flights)
    trend = windows.claim_pct.iloc[-1] / windows.claim_pct.iloc[-2]

    t_out = t.reset_index()
    md += ["## Q4. Pricing tiers and back-test", "",
           f"Assumptions: payout ${PAYOUT:.0f} per claim, target loss ratio {LOSS_RATIO:.0%} "
           f"(60 cents of every premium dollar paid back as claims). Tier cut-offs set on training data "
           f"at 50/30/15/5% of flights.", "",
           t_out.assign(premium=t_out.premium.map("${:.2f}".format))[
               ["tier", "share_of_flights_%", "train_claim_pct", "premium", "test_claim_pct", "test_loss_ratio_%"]]
           .rename(columns={"tier": "Tier", "share_of_flights_%": "Share of flights %",
                            "train_claim_pct": "Claim % (train)", "premium": "Premium",
                            "test_claim_pct": "Claim % (test year)", "test_loss_ratio_%": "Loss ratio % (test year)"})
           .round(2).to_markdown(index=False), "",
           f"- **Tiered pricing, test year:** loss ratio **{tier_lr:.1f}%** (target {LOSS_RATIO:.0%}).",
           f"- **One flat price** (${flat_price:.2f} for every flight), test year: loss ratio **{flat_lr:.1f}%**.",
           f"- **The gap between these two totals comes from rounding prices up to .99, not from the tiers.** With exact "
           f"(unrounded) prices: tiers {tier_lr_exact:.1f}%, flat {flat_lr_exact:.1f}%. The benefit of tiers is that each "
           f"risk group pays for its own claims (table below).",
           f"- Claim rate by 12-month window: " + ", ".join(
               f"{w} {r:.2f}%" for w, r in zip(windows.window, windows.claim_pct)) +
           f". The last year was {100 * (trend - 1):.0f}% riskier than the year before.", ""]

    # ---- Part 1 of Q4: which flights get which price?
    by_month = train.pivot_table(index="month", columns="tier", values="flights", aggfunc="sum", observed=True).fillna(0)
    by_month = 100 * by_month.div(by_month.sum(axis=1), axis=0)
    expensive = by_month["C"] + by_month["D (high)"]
    assert set(expensive.nlargest(2).index) == {1, 7} and (by_month.loc[[9, 10, 11], "A (low)"] > 80).all(), \
        "tiers-by-month title no longer matches the data"
    month_names = [calendar.month_abbr[m] for m in by_month.index]
    fig, ax = ch.new_figure(8, 4)
    bottom = np.zeros(len(by_month))
    for tn, p, color in zip(TIER_NAMES, t_out.premium, ch.ORDINAL_4):
        v = by_month[tn].to_numpy()
        ax.bar(month_names, v, bottom=bottom, width=0.72, color=color, edgecolor="white", linewidth=1.5,
               label=f"{tn}: \\${p:.2f}")
        bottom += v
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Share of the month's flights")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=4)
    ax.set_title("January and July flights cost the most to insure; autumn flights are mostly the cheapest")
    ch.subtitle(ax, "Share of each month's flights in each price tier (Oct 2023 – Sep 2025, the years used to set the prices)")
    ch.save(fig, "q4_tiers_by_month")

    # one airline, one airport, four prices: each example must sit fully inside one tier
    examples = []
    for tn, m, band in [("A (low)", 10, "Midday 12-14"), ("B", 3, "Midday 12-14"),
                        ("C", 1, "Early 05-08"), ("D (high)", 7, "Evening 18-20")]:
        e = train[(train.brand_code == "AA") & (train.origin_grp == "DFW") & (train.month == m) & (train.dep_band == band)]
        assert (e.tier == tn).all() and len(e), f"example for tier {tn} is no longer fully in that tier"
        examples.append({"Tier": tn, "Example": f"American from Dallas (DFW), {calendar.month_name[m]}, {band}",
                         "Price": f"${t.premium[tn]:.2f}", "Flights in training": f"{e.flights.sum():,}"})
    md += ["### Which flights get which price?", "",
           "Same airline and airport, four different prices:", "", pd.DataFrame(examples).to_markdown(index=False), "",
           "![Tiers by month](../figures/q4_tiers_by_month.png)", "",
           by_month.round(1).rename_axis("Month").reset_index().to_markdown(index=False), ""]

    # ---- Part 2 of Q4: would we have made money? (one policy per flight in the test year)
    money = t_out[["tier", "premium", "test_flights", "test_premiums", "test_payouts"]].copy()
    money.columns = ["tier", "price", "policies", "collected", "paid"]
    total = money[["policies", "collected", "paid"]].sum()
    money.loc[len(money)] = ["All flights", total.collected / total.policies, total.policies, total.collected, total.paid]
    money["paid_each"] = money.paid / money.policies
    money["kept_each"] = money.price - money.paid_each
    money["kept_pct"] = 100 * money.kept_each / money.price
    kept_all = money.kept_pct.iloc[-1]
    assert (money.kept_each > 0).all() and (money.kept_pct < 100 * (1 - LOSS_RATIO)).all(), "money title no longer true"
    fig, ax = ch.new_figure(8, 3.8)
    y = np.array([0, 1, 2, 3, 4.4])                                # gap before the "All flights" bar
    ax.barh(y, money.paid_each, height=0.62, color=ch.MUTED, edgecolor="white", linewidth=2, label="Paid out in claims")
    ax.barh(y, money.kept_each, left=money.paid_each, height=0.62, color=ch.SERIES[0], edgecolor="white", linewidth=2,
            label="Kept by the insurer (before running costs)")
    for yi, r in zip(y, money.itertuples()):
        ax.text(r.paid_each / 2, yi, f"\\${r.paid_each:.2f}", ha="center", va="center", fontsize=9, color=ch.INK)
        ax.text(r.price + 0.15, yi, f"keeps \\${r.kept_each:.2f} ({r.kept_pct:.0f}%)", va="center", fontsize=9, color=ch.INK)
    ax.set_yticks(y, [f"{n}: \\${p:.2f}" if n != "All flights" else f"Average: \\${p:.2f}"
                      for n, p in zip(money.tier, money.price)])
    ax.invert_yaxis()
    ax.set_xlim(0, money.price.max() * 1.22)
    ax.set_xticks([0, 5, 10, 15], ["\\$0", "\\$5", "\\$10", "\\$15"])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Average per policy sold")
    ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.17), ncol=2)
    ax.set_title(f"Every tier made money after claims, but we kept {kept_all:.0f}% instead of the planned {1 - LOSS_RATIO:.0%}")
    ch.subtitle(ax, "Where the price of one policy goes, if every flight from Oct 2025 to Sep 2026 had one policy")
    ch.save(fig, "q4_money_per_policy")

    test["collected"] = test.flights * test.tier.map(t.premium).astype(float)
    test["paid"] = test.claims * PAYOUT
    monthly = test.groupby("month")[["collected", "paid"]].sum().loc[[10, 11, 12, *range(1, 10)]] / 1e6
    monthly["kept"] = monthly.collected - monthly.paid
    losing = [calendar.month_name[m] for m in monthly.index[monthly.kept < 0]]
    # would the three factors we left out have made the prices better?
    s7 = train.sort_values("p7")
    cut7 = [float(s7.p7[(s7.flights.cumsum() / s7.flights.sum()) >= s].iloc[0]) for s in np.cumsum(TIER_SHARES)[:-1]]
    g7 = s7.groupby(np.digitize(s7.p7, cut7, right=True))[["flights", "claims"]].sum()
    prem7 = (g7.claims / g7.flights).map(price).to_numpy()[np.digitize(test.p7, cut7, right=True)]
    kept7 = 100 * (1 - test.paid.sum() / (test.flights.to_numpy() * prem7).sum())
    md += ["### Would we have made money?", "",
           f"If every flight in the test year had one policy: collected **${total.collected / 1e6:.1f}M**, paid out "
           f"**${total.paid / 1e6:.1f}M**, kept **${(total.collected - total.paid) / 1e6:.1f}M** ({kept_all:.0f}% of the "
           f"money collected; planned {1 - LOSS_RATIO:.0%}), before running costs.", "",
           "![Money per policy](../figures/q4_money_per_policy.png)", "",
           pd.DataFrame({"Tier": money.tier, "Price": money.price, "Policies": money.policies.map("{:,.0f}".format),
                         "Collected $M": money.collected / 1e6, "Paid out $M": money.paid / 1e6,
                         "Kept $M": (money.collected - money.paid) / 1e6, "Paid out per policy": money.paid_each,
                         "Kept per policy": money.kept_each, "Kept %": money.kept_pct})
           .round(2).to_markdown(index=False), "",
           f"By month ($M). Months that lost money: **{', '.join(losing)}**.", "",
           monthly.round(2).rename(index=lambda m: calendar.month_abbr[m])
           .rename(columns={"collected": "Collected", "paid": "Paid out", "kept": "Kept"})
           .rename_axis("Month").reset_index().to_markdown(index=False), "",
           f"**How much of this is rounding?** Prices are rounded up to .99. At exact prices the insurer would have kept "
           f"**${100 - tier_lr_exact:.0f}** of every $100 instead of ${kept_all:.0f}, and tier A would have lost money:", "",
           pd.DataFrame({"Tier": t_out.tier, "Exact price": t_out.train_claim_pct / LOSS_RATIO * PAYOUT / 100,
                         "Price": t_out.premium,
                         "Kept % at exact price": 100 * (1 - t_out.test_claim_pct / t_out.train_claim_pct * LOSS_RATIO),
                         "Kept % at .99 price": 100 - t_out["test_loss_ratio_%"]}).round(2).to_markdown(index=False), "",
           f"**Were the other three factors worth adding?** No: with seven factors the insurer would have kept "
           f"{kept7:.1f}% instead of {kept_all:.1f}%.", "", "### Expected vs actual claims", ""]

    # chart: predicted (train) vs actual (test) claim rate per tier
    fig, ax = ch.new_figure(8, 4)
    x = np.arange(len(t_out))
    ax.bar(x - 0.18, t_out.train_claim_pct, width=0.34, color=ch.SERIES[0], label="Expected: Oct 2023 – Sep 2025 (prices set from this)",
           edgecolor="white", linewidth=2)
    ax.bar(x + 0.18, t_out.test_claim_pct, width=0.34, color=ch.SERIES[1], label="Actual: Oct 2025 – Sep 2026 (a year the prices never saw)",
           edgecolor="white", linewidth=2)
    for xi, (a, b) in enumerate(zip(t_out.train_claim_pct, t_out.test_claim_pct)):
        ax.text(xi - 0.18, a + 0.15, f"{a:.1f}", ha="center", fontsize=9, color=ch.INK)
        ax.text(xi + 0.18, b + 0.15, f"{b:.1f}", ha="center", fontsize=9, color=ch.INK)
    ax.set_xticks(x, [f"{n}\n{p}" for n, p in zip(t_out.tier, t_out.premium.map('${:.2f}'.format))])
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Claims per 100 flights")
    ax.set_ylim(0, t_out.test_claim_pct.max() * 1.12)
    ax.legend(loc="upper left")
    ax.set_title("Why we kept less than planned: every tier had more claims than expected")
    ch.subtitle(ax, "The order still held: A had the fewest claims and D the most. Price shown under each tier")
    ch.save(fig, "q4_tier_backtest")
    md += ["![Tier back-test](../figures/q4_tier_backtest.png)", ""]

    # what's in each tier (examples)
    def top_mix(col: str, tier: str, n: int = 3) -> str:
        g = train[train.tier == tier].groupby(col).flights.sum().sort_values(ascending=False)
        return ", ".join(f"{k} {100 * v / g.sum():.0f}%" for k, v in g.head(n).items())
    mix = pd.DataFrame([{"Tier": tn, "Top departure bands": top_mix("dep_band", tn),
                         "Top months": top_mix("month", tn), "Top origins": top_mix("origin_grp", tn)}
                        for tn in TIER_NAMES])
    md += ["### What is in each tier (training flights)", "", mix.to_markdown(index=False), ""]

    # chart: loss ratio of each risk group in the test year, one flat price vs tier prices.
    # Overall totals are NOT a fair comparison of the two: tier prices average out to the flat price, and any gap
    # between the totals comes from rounding each price up to .99 (see the exact-price figures above).
    flat_by_tier = (100 * t_out.test_claims * PAYOUT / (t_out.test_flights * flat_price)).to_numpy()
    tier_by_tier = t_out["test_loss_ratio_%"].to_numpy()
    tier_exact = (100 * t_out.test_claim_pct / t_out.train_claim_pct * LOSS_RATIO).to_numpy()   # unrounded prices
    assert flat_by_tier[-1] > 100 and tier_by_tier.max() < 100, "chart title no longer matches the data"
    fig, ax = ch.new_figure(8, 4.4)
    x = np.arange(len(t_out))
    for off, vals, color, name in [(-0.18, flat_by_tier, ch.MUTED, f"Everyone pays \\${flat_price:.2f}"),
                                   (0.18, tier_by_tier, ch.SERIES[0], "Each group pays its tier price")]:
        ax.bar(x + off, vals, width=0.34, color=color, edgecolor="white", linewidth=2, label=name)
        for xi, v in zip(x + off, vals):
            ax.text(xi, v + 3, f"{v:.0f}%", ha="center", fontsize=9, color=ch.INK, zorder=5,
                    bbox=dict(facecolor="white", edgecolor="none", pad=1))      # keeps the 60% line off the label
    for level, text in [(100, "100%: all the money goes to claims"), (LOSS_RATIO * 100, f"{LOSS_RATIO:.0%}: target")]:
        ax.axhline(level, color=ch.INK_2, linewidth=1, linestyle=(0, (4, 3)))
        ax.annotate(text, (1, level), xycoords=("axes fraction", "data"), xytext=(5, 0), textcoords="offset points",
                    ha="left", va="center", fontsize=8.5, color=ch.INK_2)
    ax.set_xticks(x, [f"{n}\n\\${p:.2f}" for n, p in zip(t_out.tier, t_out.premium)])
    ax.set_ylim(0, flat_by_tier.max() * 1.12)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Money collected that was paid back")
    ax.legend(loc="upper left")
    ax.set_title("One flat price loses money on the riskiest flights; tier prices don't")
    ch.subtitle(ax, "Share of the money collected from each group that was paid back as claims, Oct 2025 – Sep 2026. "
                    "Tier price shown under each group")
    ch.save(fig, "q4_loss_ratio")
    md += ["### Why not one flat price?", "", "![Loss ratio by risk group, flat price vs tiers](../figures/q4_loss_ratio.png)", "",
           pd.DataFrame({"Tier": t_out.tier, "Loss ratio % at flat price": flat_by_tier,
                         "Loss ratio % at tier price": tier_by_tier,
                         "Loss ratio % at exact tier price": tier_exact}).round(1).to_markdown(index=False), ""]

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
