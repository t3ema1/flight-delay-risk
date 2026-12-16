# Flight-delay insurance: raise prices and launch in the West

**To:** Head of Pricing, Head of Product  |  **From:** Data Analytics  |  **Date:** December 2026

**We can launch this product, but not at the planned prices.** In the latest 12 months we would have kept only **$29 of
every $100** collected, and our target is $40. Without the rounding of prices up to .99, it would have been **$21**. We
recommend two changes before launch: slightly higher prices with a buffer for bad years, and starting in the West.

*The product: the customer pays $2.99 to $14.99 and receives $100 if the flight is cancelled, diverted or 3+ hours late.*

## What we found
- **A bad year adds about the same number of claims to every flight.** Claims rose by about 1 per 100 flights for safe and
  risky flights alike, mostly because more flights were cancelled. A claim costs $100 whatever the policy costs, so this hit
  the cheapest price hardest. Its claims rose 77%, and the other prices' claims rose 8% to 25%.
- **The cheapest price has almost no buffer.** It covers half of all flights and would have kept only $9 of every $100. At the
  exact calculated price ($2.55, not $2.99) it would have lost money.
- **Unexpected months lose money, not risky ones.** July had more claims than November, but the prices expected them.
  November 2025 was a surprise: the government ordered flight cuts, and weather cancellations and long delays doubled.

## What we recommend

**1. Raise all four prices by $1 to $2, with a flat shock charge** (Head of Pricing). The new prices use the latest two years
of claims, plus the same **$0.70** on every policy as a buffer for bad years:

| Risk of the flight | Low | Medium | High | Very high | Kept of every $100 |
|---|---|---|---|---|---|
| Planned price | $2.99 | $5.99 | $9.99 | $14.99 | $29 |
| Latest claims ÷ 0.60, + $0.70 | $4.03 | $7.02 | $10.71 | $17.13 | $40* |
| **New price** (nearest .99) | **$3.99** | **$6.99** | **$10.99** | **$16.99** | **$40*** |

*\*If the latest year repeats.* This $40 no longer depends on rounding. For every 100,000 policies, we would keep about
**$264,000 instead of $160,000**, and still more in total even if we lost up to 39% of sales (if those customers are average risks).

**2. Launch in the West first** (Head of Product). It has 30% of all flights and is the only region that beat the $40 target
in both years. At exact prices it would have kept $50, then $39: just under the target, but still far ahead of the others.
Choose the region, not single airports: JFK would have kept $49 one year and lost $1 the next.

![Only the West beat the target in both years](figures/memo_launch_regions.png)

## What we don't know yet
- **How many people will buy.** We have flight data, not customer data. A small price test in the West would tell us.
- **What next year brings.** The $40 is an estimate, not a test. With 10% more claims, we would keep $34. The $0.70 is
  based on one bad year; after another surprise of the same size, we would keep $32, and no price would lose money.
- **Running costs.** All figures are before staff, marketing and other costs, so "kept" is not profit.

## Decisions we need
1. **Head of Pricing:** approve the new price list and the $0.70 shock charge.
2. **Head of Product:** confirm the West as the launch region, starting with a price test.

---
*Based on 28.4 million US flights, January 2023 – September 2026 (US Bureau of Transportation Statistics). Prices use the 27.4
million flights of the 8 airlines still flying. Assumes one policy per flight. West = the 13 western states, including Alaska
and Hawaii. Details: `reports/analysis/recommendations_results.md`.*
