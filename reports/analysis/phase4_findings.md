# Flight-delay insurance: what drives the risk, and how to price it

**The business case.** A travel-insurance startup wants to sell flight-delay insurance: a traveller pays a small premium
when booking, and receives **$100** if the flight is badly disrupted. To launch, the company needs to know how often
flights go wrong, what makes some flights riskier than others, and what to charge.

**The data.** 28.4 million US domestic flights, January 2023 to September 2026, from the US Bureau of Transportation
Statistics (BTS). This is every scheduled flight of the large US airlines. Prices and trends use the 27.4 million flights of
the 8 airlines still flying, because Spirit and Hawaiian can no longer be insured.

## Key terms
| Term | Meaning |
|---|---|
| **Claim** | The flight arrived **3+ hours late**, was **cancelled**, or was **diverted** to another airport. The customer is paid $100 |
| **Claim rate** | Share of flights that would lead to a claim. 3% = 3 flights in every 100 |
| **Like-for-like** | Comparing one factor while everything else stays the same. Example: "July vs November" for the same airlines, airports and departure times. This separates a real effect from a coincidence |
| **Price tier** | A price level. Each flight is put in one of four tiers by its expected risk |
| **Loss ratio** | Share of premium money paid back as claims. The target is **60%**: 60 cents of every dollar pays claims, and 40 cents covers costs and profit |
| **Points** | The difference between two percentages. 3% → 4% is "+1 point" (which is a 33% increase) |

## Summary
1. **About 1 flight in 30 would lead to a claim**, and that rate is **rising**: from 2.9% to 4.0% in two years.
   Most of the rise comes from **cancellations**.
2. **When you fly matters most.** July and January flights claim about **5 times** as often as November flights.
   Evening flights are riskier than morning flights.
3. **Where and with whom matters too.** The riskiest airline (Frontier) and airport (New York LaGuardia) are about
   2.5 times as risky as the safest (Southwest, Phoenix).
4. **Four price tiers ($2.99 to $14.99) would have made money last year**, but less than planned: $29 kept of every
   $100 collected, not $40, because the year had more claims than the years the prices were based on. Without rounding prices
   up to .99, it would have been $21.
5. **The bad year added about the same number of claims to every flight**, safe or risky: about 1 more per 100. That hit the
   cheapest price hardest, so every price needs the same extra amount in dollars, not the same percentage.
6. **Risk should be re-checked every month.** In November 2025 a government order cut flights at 40 airports,
   and the claim rate tripled in a month that is normally the safest of the year.

---

## 1. How often do flights go wrong?
Across all flights, **3.3%** would have led to a claim. Cancellations account for almost half of that (1.6 points),
3+ hour delays almost half (1.5), and diversions the rest (0.3).

**Airlines differ a lot.** Southwest has the fewest claims and JetBlue the most.

![Claim rate by airline](../figures/q1_claim_rate_by_brand.png)

> **Being on time is not the same as being low-risk.** Delta has the best on-time record of all airlines (82% of flights
> on time), but sits mid-table for claims. Southwest is the opposite: fewer flights on time (78%), but the fewest claims.
> A claim needs a cancellation or a *very long* delay, and a 20-minute delay doesn't count.

**Airports differ even more.** The New York and Washington airports have the most claims, and the West has the fewest.

![Claim rate by airport](../figures/q1_claim_rate_busiest_airports.png)

## 2. Why do flights go wrong?
Airlines must report the cause of every delay. Two patterns matter for an insurer.

**Delays pile up through the day.** The first flights of the morning leave with almost no delay from earlier flights.
By evening, the "late incoming plane" delay is about 8 times larger: one late plane makes its next flights late too.
This is why evening flights are riskier.

![Delay causes by hour](../figures/q2_delay_causes_by_hour.png)

**Weather is a small cause of delays but the main cause of cancellations.** Extreme weather causes only 6% of
delay minutes, but **60% of cancellations**, and almost 80% in January and February. January has the most cancellations (3.4% of
flights). July comes second, with a mix of storms, airline problems and congested airspace.

![Cancellation reasons by month](../figures/q2_cancellation_reasons_by_month.png)

## 3. What really drives the risk?
Simple comparisons can mislead. For example, an airline that flies mostly out of New York looks risky partly because of New York.
To find the real drivers, I built a statistical model with seven facts about each flight and compared each factor **like-for-like**: change only that
one thing, and keep everything else about the flights the same.

![What moves the risk](../figures/q3_what_moves_risk.png)

- **Month of travel** has by far the biggest effect: **5.7%** in July and 5.4% in January, vs **1.1%** in November.
- **Airline** and **departure airport** come next. Frontier is the riskiest airline like-for-like (4.2% vs 1.7% for
  Southwest). JetBlue's high rate is partly explained by its New York base: like-for-like it is mid-table.
- **Departure time:** 3.9% for evening flights vs 2.3% for 09:00–11:00.
- **Day of week and flight distance** hardly matter.
- **Flights operated by regional partner airlines aren't riskier.** They look riskier in the raw data (3.5% vs 2.8%),
  but only because they fly from busier airports at busier times. Like-for-like, there's no difference, so pricing
  doesn't need a partner factor.

**So the prices use four facts:** month, departure time, airline and departure airport. Every price and dollar amount in this
report, the dashboard and the memo comes from that one four-factor model.

![Risk by month, time, airline and day](../figures/q3_risk_by_factor.png)

## 4. How should we price it?
**The question:** can we turn the risk into a few simple price levels, and *if we had sold these policies last year, would
we have made money?*

**The answer:** yes to both. Four prices, from **$2.99 to $14.99**, would have collected more than they paid out in every
tier. But the insurer would have kept **$29 of every $100, not the $40 it planned**, because the year had more claims than
expected.

### Which flights get which price?
I sorted flights from safest to riskiest and split them into four groups (tiers). Each price covers the claims expected
for its group, with 40% left over for running costs and profit: **expected claim rate × $100 ÷ 0.60**, rounded up to .99.

| Tier | Share of flights | Expected claims per 100 flights | Price | Example: American Airlines from Dallas (DFW) |
|---|---|---|---|---|
| A (low risk) | 50% | 1.5 | **$2.99** | October, midday |
| B | 30% | 3.2 | **$5.99** | March, midday |
| C | 15% | 5.7 | **$9.99** | January, early morning |
| D (high risk) | 5% | 8.5 | **$14.99** | July, evening |

The month matters most. More than 60% of January and July flights fall in the two most expensive tiers, while about 88% or
more of September to November flights get the cheapest price.

![Price tiers by month](../figures/q4_tiers_by_month.png)

### Would we have made money?
I set the prices using Oct 2023 – Sep 2025, then **tested them on the following year** (Oct 2025 – Sep 2026), as if the
product had launched in October 2025 and every flight had one policy.

| | Collected | Paid out in claims | Kept |
|---|---|---|---|
| Planned, per $100 collected | $100 | $60 | $40 |
| **Actual, per $100 collected** | **$100** | **$71** | **$29** |
| Actual, total | $42.7M | $30.4M | $12.3M |

**Yes, but less than planned.** Every tier collected more than it paid out. "Kept" is **before running costs** such as
staff and marketing, which the data doesn't include, so it is not profit.

> **$8 of the $29 comes from rounding.** Each price was rounded *up* to .99, so tier A costs $2.99 instead of the calculated
> $2.55. At the exact prices, the insurer would have kept only **$21** of every $100, and tier A would have **lost** money
> (−$6 of every $100). The rounding hid how weak the cheapest price is.

### Why less than planned?
Every tier had more claims than the prices expected. The sorting still worked: A had the fewest claims and D the most.
The *order* of the prices was right, but the *level* was too low, because the test year was 28% riskier than the year
before (section 5).

![Expected vs actual claims](../figures/q4_tier_backtest.png)

### The most important finding: bad years hit every flight by the same amount
Claims in tier A rose by **77%**. In the other tiers they rose by only 8% to 25%. That looks as if safe flights became much more
dangerous. They didn't. Measured in claims per 100 flights, safe and risky flights rose by **about the same amount: 1 more claim per 100**.

![A flat rise fits, a proportional rise doesn't](../figures/q4_flat_shock.png)

Each dot is 5% of all flights, from the safest to the riskiest. The dots follow the blue line (the same extra claims for everyone), not
the dashed line (the same percentage for everyone). The blue line misses by 0.3 claims per 100 flights, and the dashed line by 0.8.

**Why it matters for prices.** The rule "expected claims ÷ 0.60" leaves a buffer in proportion to the price: about $1 on a
$2.55 policy, but $5.60 on a $14.09 one. The surprise cost about $1 per policy *everywhere*. So the cheap policies, half of
all flights, had almost nothing left.

**What to do about it:** add the same amount in dollars to every policy, a flat **shock charge**. Collecting the same extra
money as a percentage would protect tier A much less: it would have kept $19 of every $100, instead of $35 with a flat amount.
The [insights memo](../insights_memo.md) uses a charge of $0.70.

*Limits: this is one bad year. The year before also fits a flat rise better, but that rise was small (0.2 claims per 100 flights), so it
is weak evidence. The dots aren't perfect either: the middle groups rose a little less than the safest and the riskiest.*

### Weak spots
- **The cheapest tier (A) barely made money:** it kept 28 cents per $2.99 policy, and only because of rounding.
- **Three of the 12 months lost money:** November, December and March. The worst was November 2025, when the government
  ordered flight cuts (section 5). November is normally the safest month, so almost all its flights had the cheapest price.

> **Why not one price for everyone?** It would be $4.99. But on the riskiest flights the insurer would have paid out
> almost $2 for every $1 collected. Safe travellers would pay too much to cover that, and might not buy.
> Tiers make each group pay for its own risk.

## 5. What is changing?
The claim rate rose **28%** in the latest year. **Cancellations** caused about three-quarters of the increase.

![Claim trend](../figures/q5_claim_trend.png)

The latest year was worse in 8 of 12 months. The biggest jumps came in **November, March and January**.

![Monthly claim rate vs prior year](../figures/q5_monthly_vs_prior_year.png)

> **November 2025 is a real-world event the data captured.** On 7 November 2025, during the US government shutdown, the
> FAA ordered airlines to cut flights at 40 busy airports because air-traffic controllers were working without pay
> ([NPR](https://www.npr.org/2025/11/07/nx-s1-5601586/flight-cuts-government-shutdown)). In our data, cancellations
> coded as "air traffic" jumped to 1.42% of flights that month, from 0.02% a year earlier.

The increase hit almost everywhere (29 of 34 large airports), but most in **New York, Chicago and Boston**.

![Airport movers](../figures/q5_airport_movers.png)

---

## Recommendations
These are the first recommendations from the analysis. The final ones, with their value, are in the
[insights memo](../insights_memo.md).

1. **Price by month, departure time, airline and departure airport**, in four simple tiers. Leave out day of week,
   distance and partner airline: adding them would change the result by less than $0.20 of every $100.
2. **Add a flat shock charge** to every price, so that the cheapest tier can survive a bad year too.
3. **Re-check prices every month** and update them with the latest data. Prices based only on the earlier years turned
   out too low.
4. **Watch for one-off shocks** such as storms, strikes or government orders. They can spike claims across the whole
   market at once, and a single event can wipe out a month's profit.
5. **Consider launching in lower-risk markets** (West Coast, Mountain states), where prices can be low and claims are
   fewer. Expand to New York and Washington with higher tiers.

## What this analysis can't tell us
- **Individual flights can't be predicted precisely.** The model ranks a flight that ends in a claim above one that
  doesn't about 62% of the time (50% would be a coin flip). Most claims come from storms and air-traffic problems that
  nobody knows about at booking. That's normal for insurance, which works on averages across many policies.
- **Cancellation timing is unknown.** The data counts a flight cancelled a week ahead the same as one cancelled at the
  gate. A real policy would probably pay only for late cancellations, which would lower the claim rate.
- **Real customers aren't a random sample of flights.** Holiday travellers and nervous flyers may buy more often.
- **Two years per month is a short history.** One very bad storm season can push a month's price up.

---

## For analysts
- Detailed tables: [Q1 & Q2](q1_q2_results.md) · [Q3 & Q4](q3_q4_results.md) · [Q5](q5_results.md)
  (including the like-for-like airport chart, the partner-airline chart, model coefficients and accuracy).
- Pricing detail: [money per policy, by tier](../figures/q4_money_per_policy.png) and
  [one flat price vs tier prices](../figures/q4_loss_ratio.png). The shock charge, the rounding comparison and the new prices
  are in [recommendations_results.md](recommendations_results.md).
- Method: binomial GLM (logistic regression). The seven-factor model on 308k aggregated flight groups is used only for section 3
  ("like-for-like" = partial dependence). All prices come from the four-factor model, back-tested on a held-out year (AUC 0.62;
  0.63 with seven factors).
- Code: `src/analysis/` (`q1_q2_reliability_causes.py`, `q3_q4_risk_pricing.py`, `q3_plain.py`, `q5_monitoring.py`,
  `recommendations.py`, `shock.py`).
  Re-run any module with `python -m src.analysis.<module>`.
- Scope: pricing and trend charts use the 8 airlines still flying in September 2026. Spirit and Hawaiian are
  excluded because they no longer appear in the data after May 2026 and December 2025.
