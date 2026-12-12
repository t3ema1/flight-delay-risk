"""Q3 in plain language: turn the claim model into "claim chance" percentages a non-technical reader can follow.

Method ("like-for-like" claim chance, also called partial dependence):
for one factor at a time, pretend every training flight had the same value of that factor (e.g. every flight departs
in July), keep everything else about each flight as it really was, and average the model's predicted claim chance.
The difference between "all in July" and "all in October" is then the effect of the month alone, not of the
airports, airlines or times that happen to be busy in July.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.analysis import charts as ch
from src.analysis.data import query

ROOT = Path(__file__).resolve().parents[2]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DEP_BANDS = ["Early 05-08", "Morning 09-11", "Midday 12-14", "Afternoon 15-17", "Evening 18-20", "Night 21-04"]
PLAIN = {"month": "Month of travel", "brand_code": "Airline", "dep_band": "Departure time",
         "origin_grp": "Departure airport", "day_name": "Day of week", "distance_band": "Flight distance",
         "is_partner_operated": "Flown by a regional partner"}


def _brand_names() -> dict[str, str]:
    ref = pd.read_csv(ROOT / "data" / "reference" / "carriers.csv")
    return {r.iata_code: r.carrier_name.split(" ")[0] for r in ref.itertuples()}  # "Southwest", "JetBlue", ...


def _airport_cities() -> dict[str, str]:
    a = query("SELECT iata_code, city_name FROM core.dim_airport")
    return {r.iata_code: str(r.city_name).split(",")[0] for r in a.itertuples()}


def short_label(f: str, v, brands: dict, cities: dict) -> str:
    if f == "month":
        return MONTHS[int(v) - 1][:3]
    if f == "brand_code":
        return brands.get(v, v)
    if f == "origin_grp":
        return "Smaller airports" if v == "Other" else f"{v} {cities.get(v, '')}".strip()
    if f == "is_partner_operated":
        return "Partner" if int(v) == 1 else "Own aircraft"
    if f == "distance_band":
        return str(v).split(" ")[0]
    if f == "dep_band":
        return str(v).replace(" ", " ")
    return str(v)


def like_for_like(model, X: pd.DataFrame, cells: pd.DataFrame, f: str) -> pd.DataFrame:
    """Average predicted claim chance (%) if every flight had level v of factor f; plus the raw rate per level."""
    params = model.params
    eta = X.to_numpy() @ params.to_numpy()
    fcols = [c for c in X.columns if c.startswith(f + "_")]
    eta0 = eta - X[fcols].to_numpy() @ params[fcols].to_numpy()
    w = cells.flights.to_numpy()
    raw = cells.groupby(f).agg(flights=("flights", "sum"), claims=("claims", "sum"))
    rows = []
    for v in raw.index:
        p = 1 / (1 + np.exp(-(eta0 + params.get(f"{f}_{v}", 0.0))))
        rows.append({"level": v, "like_for_like_pct": 100 * (p * w).sum() / w.sum(),
                     "raw_pct": 100 * raw.loc[v, "claims"] / raw.loc[v, "flights"], "flights": int(raw.loc[v, "flights"])})
    return pd.DataFrame(rows)


def _avg_line(ax, avg: float, vertical: bool = False, label: bool = True) -> None:
    (ax.axvline if vertical else ax.axhline)(avg, color=ch.INK_2, linewidth=1, linestyle=(0, (4, 3)), zorder=1)
    if label:
        if vertical:
            ax.annotate(f"average {avg:.1f}%", (avg, 1), xycoords=("data", "axes fraction"), xytext=(0, 3),
                        textcoords="offset points", fontsize=8, color=ch.INK_2, va="bottom", ha="center")
        else:
            ax.annotate(f"average {avg:.1f}%", (1, avg), xycoords=("axes fraction", "data"), xytext=(0, 3),
                        textcoords="offset points", fontsize=8, color=ch.INK_2, ha="right")


def _bars(ax, labels, values, avg, ymax, title, horizontal=False):
    """Bars in one hue; only the lowest and highest bars carry a value label."""
    lo, hi = int(np.argmin(values)), int(np.argmax(values))
    pos = np.arange(len(values))
    if horizontal:
        ax.barh(pos, values, height=0.62, color=ch.SERIES[0], edgecolor="white", linewidth=2)
        ax.set_yticks(pos, labels)
        ax.invert_yaxis()
        ax.set_xlim(0, ymax)
        ax.grid(axis="y", visible=False)
        for i in {lo, hi}:
            ax.text(values[i] + ymax * 0.015, i, f"{values[i]:.1f}%", va="center", fontsize=8.5, color=ch.INK)
        _avg_line(ax, avg, vertical=True, label=False)
    else:
        ax.bar(pos, values, width=0.7, color=ch.SERIES[0], edgecolor="white", linewidth=2)
        ax.set_xticks(pos, labels)
        ax.set_ylim(0, ymax)
        ax.grid(axis="x", visible=False)
        for i in {lo, hi}:
            ax.text(i, values[i] + ymax * 0.015, f"{values[i]:.1f}%", ha="center", fontsize=8.5, color=ch.INK)
        _avg_line(ax, avg, label=False)
    ax.set_title(title, fontsize=10.5, pad=8)


def _fig_title(fig, title: str, sub: str, y: float = 1.04, gap: float = 0.035) -> None:
    fig.text(0.01, y, title, fontsize=13, fontweight="bold", color=ch.INK, ha="left", va="bottom")
    fig.text(0.01, y - gap, sub, fontsize=9, color=ch.INK_2, ha="left", va="bottom")


def plain_q3(model, X: pd.DataFrame, cells: pd.DataFrame) -> list[str]:
    brands, cities = _brand_names(), _airport_cities()
    avg = 100 * cells.claims.sum() / cells.flights.sum()
    res = {f: like_for_like(model, X, cells, f) for f in PLAIN}
    for f, d in res.items():
        d["label"] = [short_label(f, v, brands, cities) for v in d.level]

    # ---- chart 1: how far each factor can move the claim chance (safest vs riskiest option)
    rng = pd.DataFrame([{
        "factor": PLAIN[f], "lo": d.like_for_like_pct.min(), "hi": d.like_for_like_pct.max(),
        "lo_lab": d.label[d.like_for_like_pct.idxmin()], "hi_lab": d.label[d.like_for_like_pct.idxmax()],
        "key": f} for f, d in res.items()]).assign(spread=lambda t: t.hi - t.lo).sort_values("spread", ascending=False)
    rng = rng.reset_index(drop=True)
    fig, ax = ch.new_figure(9, 4.2)
    y = np.arange(len(rng))
    ax.hlines(y, rng.lo, rng.hi, color=ch.MUTED, linewidth=3, zorder=2)
    ax.scatter(rng.lo, y, color=ch.SERIES[0], s=55, zorder=3, edgecolor="white", linewidth=2, label="Safest option")
    ax.scatter(rng.hi, y, color=ch.SERIES[1], s=55, zorder=3, edgecolor="white", linewidth=2, label="Riskiest option")
    for yi, r in rng.iterrows():
        ax.annotate(f"{r.lo_lab} {r.lo:.1f}%", (r.lo, yi), xytext=(-8, 0), textcoords="offset points",
                    ha="right", va="center", fontsize=8.5, color=ch.INK_2)
        ax.annotate(f"{r.hi_lab} {r.hi:.1f}%", (r.hi, yi), xytext=(8, 0), textcoords="offset points",
                    ha="left", va="center", fontsize=8.5, color=ch.INK_2)
    ax.set_yticks(y, rng.factor)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, rng.hi.max() * 1.3)
    ax.set_xlabel("Chance that a flight leads to a claim (%)")
    _avg_line(ax, avg, vertical=True, label=False)
    ax.legend(loc="lower right")
    top = rng.iloc[0]
    if top.key == "month":
        lo_m = MONTHS[[m[:3] for m in MONTHS].index(top.lo_lab)]
        hi_m = MONTHS[[m[:3] for m in MONTHS].index(top.hi_lab)]
        title = f"When you fly matters most: {hi_m} flights claim {top.hi / top.lo:.1f}x as often as {lo_m} flights"
    else:
        title = f"{top.factor} matters most, then {rng.factor[1].lower()} and {rng.factor[2].lower()}"
    ax.set_title(title)
    ch.subtitle(ax, "Claim chance for the safest vs riskiest option of each factor, changing only that one thing. "
                    f"Dashed line = average flight ({avg:.1f}%)")
    ch.save(fig, "q3_what_moves_risk")

    # ---- chart 2: four panels, same scale
    ymax = max(res[f].like_for_like_pct.max() for f in ["month", "dep_band", "brand_code", "day_name"]) * 1.18
    m = res["month"].sort_values("level")
    t = res["dep_band"].set_index("level").reindex(DEP_BANDS).reset_index()
    b = res["brand_code"].sort_values("like_for_like_pct")
    d = res["day_name"].set_index("level").reindex(DAYS).reset_index()
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.2), gridspec_kw={"hspace": 0.45, "wspace": 0.18, "top": 0.86})
    _bars(axes[0, 0], list(m.label), m.like_for_like_pct.to_numpy(), avg, ymax, "Month of travel")
    _bars(axes[0, 1], [x.replace(" ", "\n") for x in t.level], t.like_for_like_pct.to_numpy(), avg, ymax,
          "Scheduled departure time")
    _bars(axes[1, 0], list(b.label), b.like_for_like_pct.to_numpy(), avg, ymax, "Airline", horizontal=True)
    _bars(axes[1, 1], [x[:3] for x in d.level], d.like_for_like_pct.to_numpy(), avg, ymax, "Day of week")
    for a in axes.flat:
        a.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%") if a is not axes[1, 0] else \
            a.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    _fig_title(fig, "The month makes the biggest difference, then the airline and the time of day",
               f"Chance of a claim for each option, with everything else about the flights kept the same. "
               f"Same scale in all panels; dashed line = average flight ({avg:.1f}%)", y=0.955, gap=0.03)
    ch.save(fig, "q3_risk_by_factor")

    # ---- chart 3: airports
    ap = res["origin_grp"]
    ap = ap[ap.level != "Other"].sort_values("like_for_like_pct")
    safe, risky = ap.head(10), ap.tail(10).iloc[::-1]
    other = float(res["origin_grp"].set_index("level").loc["Other", "like_for_like_pct"])
    xmax = ap.like_for_like_pct.max() * 1.18
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), gridspec_kw={"wspace": 0.45})
    _bars(axes[0], list(safe.label), safe.like_for_like_pct.to_numpy(), avg, xmax, "10 safest of the 40 busiest",
          horizontal=True)
    _bars(axes[1], list(risky.label), risky.like_for_like_pct.to_numpy(), avg, xmax, "10 riskiest of the 40 busiest",
          horizontal=True)
    for a in axes:
        a.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    hi_ap, lo_ap = risky.iloc[0], safe.iloc[0]
    _fig_title(fig, f"Departing from {hi_ap.label.split(' ', 1)[1]} ({hi_ap.level}) is "
                    f"{hi_ap.like_for_like_pct / lo_ap.like_for_like_pct:.1f}x as risky as from "
                    f"{lo_ap.label.split(' ', 1)[1]} ({lo_ap.level})",
               f"Chance of a claim by departure airport, with airline, month, time and route length kept the same. "
               f"Dashed line = average flight ({avg:.1f}%)")
    ch.save(fig, "q3_risk_by_airport")

    # ---- chart 4: are regional partners riskier?
    pt = res["is_partner_operated"].set_index("level")
    fig, ax = ch.new_figure(7.5, 4)
    x = np.array([0, 1])
    own = [pt.loc[0, "raw_pct"], pt.loc[0, "like_for_like_pct"]]
    par = [pt.loc[1, "raw_pct"], pt.loc[1, "like_for_like_pct"]]
    ax.bar(x - 0.18, own, width=0.34, color=ch.SERIES[0], edgecolor="white", linewidth=2,
           label="Flown by the airline itself")
    ax.bar(x + 0.18, par, width=0.34, color=ch.SERIES[1], edgecolor="white", linewidth=2,
           label="Flown by a regional partner")
    for xi, (o, p) in enumerate(zip(own, par)):
        ax.text(xi - 0.18, o + 0.06, f"{o:.1f}%", ha="center", fontsize=9, color=ch.INK)
        ax.text(xi + 0.18, p + 0.06, f"{p:.1f}%", ha="center", fontsize=9, color=ch.INK)
    ax.set_xticks(x, ["As it looks in the raw data", "Like-for-like\n(same airline, airport, month, time)"])
    ax.set_ylim(0, max(own + par) * 1.3)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right")
    gap_raw, gap_adj = par[0] - own[0], par[1] - own[1]
    ax.set_title("Regional partners only look riskier because of when and where they fly"
                 if abs(gap_adj) < 0.25 * abs(gap_raw) else "Regional partner flights are riskier, even like-for-like")
    ch.subtitle(ax, "Chance of a claim: flights flown by the selling airline itself vs by its regional partners")
    ch.save(fig, "q3_partner_check")

    # ---- markdown
    md = ["### In plain words", "",
          "To see what *really* drives risk, each factor is changed on its own while everything else about the "
          "flights stays as it was (for example: every flight moved to July, same airlines, airports and times). "
          f"The average flight has a **{avg:.1f}%** chance of a claim.", "",
          "![What moves risk](../figures/q3_what_moves_risk.png)", "",
          rng.assign(**{"Safest option": rng.lo_lab + " " + rng.lo.round(1).astype(str) + "%",
                        "Riskiest option": rng.hi_lab + " " + rng.hi.round(1).astype(str) + "%",
                        "Difference (points)": rng.spread.round(1)})
          [["factor", "Safest option", "Riskiest option", "Difference (points)"]]
          .rename(columns={"factor": "Factor"}).to_markdown(index=False), "",
          "![Risk by factor](../figures/q3_risk_by_factor.png)", "",
          "![Risk by airport](../figures/q3_risk_by_airport.png)", "",
          "![Partner check](../figures/q3_partner_check.png)", ""]
    for f in ["month", "dep_band", "brand_code", "day_name", "distance_band", "is_partner_operated"]:
        dd = res[f]
        if f == "month":
            dd = dd.sort_values("level")
        elif f == "dep_band":
            dd = dd.set_index("level").reindex(DEP_BANDS).reset_index()
        elif f == "day_name":
            dd = dd.set_index("level").reindex(DAYS).reset_index()
        else:
            dd = dd.sort_values("like_for_like_pct")
        md += [f"**{PLAIN[f]}**", "", dd.assign(flights=dd.flights.map("{:,}".format))
               [["label", "like_for_like_pct", "raw_pct", "flights"]]
               .rename(columns={"label": "Option", "like_for_like_pct": "Claim chance, like-for-like %",
                                "raw_pct": "Claim rate in raw data %", "flights": "Flights"})
               .round(2).to_markdown(index=False), ""]
    ap_all = res["origin_grp"].sort_values("like_for_like_pct")
    md += ["**Departure airport** (40 busiest; 'Smaller airports' = all others)", "",
           ap_all.assign(flights=ap_all.flights.map("{:,}".format))[["label", "like_for_like_pct", "raw_pct", "flights"]]
           .rename(columns={"label": "Airport", "like_for_like_pct": "Claim chance, like-for-like %",
                            "raw_pct": "Claim rate in raw data %", "flights": "Flights"})
           .round(2).to_markdown(index=False), ""]
    return md
