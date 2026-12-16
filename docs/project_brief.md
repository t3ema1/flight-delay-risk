# Project Brief: US Flight Delay Risk & Insurance Pricing

## 1. Scenario
We are the first data analyst at a **fictional travel-insurance startup** that is launching **flight-delay insurance**.
A traveler pays a small premium when they book. If the flight is badly delayed or cancelled, they receive a fixed payout.

| Stakeholder | Needs |
|---|---|
| Head of Pricing | "Which flights are risky? I need price tiers that won't lose us money." |
| Head of Product | "Where should we launch first, and how do we explain the risk to customers?" |

## 2. Data sources
- **BTS Marketing Carrier On-Time Performance.** BTS is the **Bureau of Transportation Statistics**, the statistics
  agency of the US Department of Transportation. Major US airlines report every domestic flight sold under their brand,
  including flights operated by regional partners. One row = one flight, with the brand (marketing carrier), the airline
  flying it (operating carrier), scheduled and actual times, delay minutes, cancellation and diversion flags, and delay causes.
  URL pattern: `https://transtats.bts.gov/PREZIP/On_Time_Marketing_Carrier_On_Time_Performance_Beginning_January_2018_{YYYY}_{M}.zip`
  (~33 MB ZIP per month, published ~2 months after month end; verified 2026-12-09: latest = Sep 2026).
  *Chosen in Phase 2 over the Reporting Carrier file, which misses ~10% of flights (regional partners) and has no brand.*
- **BTS lookup tables:** carrier codes → carrier names, airport IDs → airport names.
- **OurAirports:** airport coordinates and size, for maps.
- *(Optional)* **Open-Meteo** historical weather API.

Scope: Jan 2023 → latest published month (~45 months, ~28M flights).

## 3. Key definitions
| Term | Definition |
|---|---|
| On-time | Arrived less than 15 minutes after the scheduled arrival (official DOT definition) |
| Claim event | Arrival delay ≥ 180 min **or** cancelled **or** diverted (configurable assumption) |
| Claim rate | Claim events ÷ scheduled flights |
| Expected payout | Claim rate × payout amount |
| Premium | Expected payout ÷ target loss ratio (default 0.60, i.e. 60% of premiums are paid back as claims) |

Worked example: a route with a 2% claim rate and a $100 payout → expected payout $2.00 per policy → premium $2.00 / 0.60 = **$3.33**.

## 4. Business questions, explained

### Q1: Reliability landscape
**In plain words:** how reliable is US air travel, and where is it best and worst?
**Why the business cares:** before pricing anything, we need the overall risk and how much it varies. If every flight had
the same risk, one price would be enough. Large variation is what makes tiered pricing worthwhile.
**How we measure it:** on-time %, cancellation %, diversion %, average arrival delay, split by carrier, airport, route
(origin→destination), month, day of week and departure hour.
**Example output:** "Flights departing after 6 pm are on time 68% of the time vs 85% before 9 am."

### Q2: Delay causes
**In plain words:** when flights are late, *why* are they late?
**Background:** BTS splits delay minutes into five causes:
- **Carrier:** the airline's fault (crew, maintenance, cleaning, baggage).
- **Weather:** extreme weather that stops flying.
- **NAS (National Aviation System):** air-traffic control, airport congestion, non-extreme weather.
- **Security:** security breaches, evacuations.
- **Late aircraft:** the plane arrived late from its previous flight, so this flight leaves late too.
**Why the business cares:** different causes call for different products and messages. Late-aircraft delays build up
during the day, which explains why evening flights are riskier. Weather is seasonal and regional.
**Example output:** "40% of delay minutes come from late aircraft, and that share doubles between 8 am and 8 pm."

### Q3: Risk drivers
**In plain words:** which *combinations* of factors produce the most claims?
**Why the business cares:** pricing needs to know what to charge for, not just overall averages. A Tuesday-morning flight
from a small airport may carry a tenth of the risk of a Friday-evening flight out of a congested hub in July.
**How we measure it:** claim rate by route × carrier × departure hour × month/season, with minimum sample sizes so we
don't trust a rate based on 12 flights. Statistical tests confirm which factors really matter.
**Example output:** "Departure hour and origin airport explain most of the variation. Carrier matters less than expected."

### Q4: Pricing tiers
**In plain words:** turn the risk into 3–4 simple price levels.
**Why the business cares:** customers and sales teams can't work with 10,000 different prices. Tiers like
Low / Medium / High / Very high are easy to explain, and each tier gets a premium that is profitable on average.
**How we measure it:** group flights into tiers by predicted claim rate (from month, departure time, airline, departure
airport and the other Q3 factors), compute each tier's expected payout and premium, and back-test: *if we had sold these
policies last year, would we have made money?*
**Example output:** "Tier A (60% of flights): claim rate 1.1%, premium $1.99. Tier D (5% of flights): claim rate 9%, premium $14.99."

### Q5: Monitoring
**In plain words:** is risk changing, and do our prices still fit?
**Why the business cares:** prices based on old data can become unprofitable. A route that becomes congested, or an
airline with operational trouble, has to move to a higher tier quickly.
**How we measure it:** monthly KPIs compared with last month and the same month last year, plus a list of routes that changed tier.
This is the main output of the automation.
**Example output:** "September: 14 routes moved up a tier, mostly out of EWR because of runway works."

### Q6 (stretch): Prediction model
**In plain words:** at the moment someone buys a policy, can a model predict the chance of a claim better than the tier table?
**Why the business cares:** a better prediction means sharper prices and fewer losses.
**How we measure it:** train on older months, test on newer months, and compare against the simple tier table with AUC
and calibration (does "predicted 5%" really happen about 5% of the time?).

## 5. Architecture, explained

```
BTS monthly ZIPs ─┐
Lookup tables  ───┤
OurAirports    ───┤──► [Python] ingest ──► SQL Server Express
(Open-Meteo)   ───┘                        ├── stg   (raw monthly loads)
                                           ├── core  (clean star schema)
                                           └── mart  (business-ready views)
        ├──► [Python] analysis
        ├──► [Power BI Desktop] dashboard
        └──► [Automation] monthly pipeline + auto report
```

### The three database layers
A restaurant kitchen is a useful comparison:

| Layer | Kitchen analogy | What it holds in this project | Rules |
|---|---|---|---|
| **Staging (`stg`)** | Groceries as delivered, still in the boxes | BTS columns loaded as-is, one table per source, plus `load_month` and load timestamp | No business logic. Wiped and reloaded per month |
| **Core (`core`)** | Washed, cut, prepared ingredients | A cleaned **star schema**: `fact_flights` (one row per flight) plus dimensions `dim_carrier`, `dim_airport`, `dim_route`, `dim_date`, `dim_time` | Correct types, standardized times, claim flag computed, data-quality tests pass |
| **Marts (`mart`)** | Plated dishes for each customer | Views built for one purpose: `reliability_kpis`, `delay_causes`, `route_risk`, `risk_tiers` | What Power BI and reports read. Aggregated, business names |

**Why have layers?**
- If something looks wrong, you can trace it back to the raw data in staging.
- Cleaning logic lives in **one** place (core), not copied into every report.
- Power BI stays fast and simple because it reads small, pre-aggregated marts instead of 28M raw rows.

**Star schema:** a central **fact** table of events (flights) with numbers you add up (delay minutes, counts), surrounded by
**dimension** tables that describe them (who = carrier, where = airport/route, when = date/time). Power BI is designed to work
with this shape.

### How the automation works
A Windows Task Scheduler job runs `python -m src.pipeline.run_monthly` **every week**. Each run:

1. **Check:** find the latest month already in the database and ask BTS whether the next month is published (HEAD request).
   If it isn't, log "nothing new" and stop.
2. **Download** the ZIP to `data/raw/bts/`.
3. **Validate the file:** expected columns, row count in a plausible range, dates within that month.
4. **Load staging:** delete that month from `stg`, bulk-insert the new rows.
5. **Merge into core:** delete-and-insert that month in `fact_flights`, add any new carriers or airports to the dimensions.
   Because a month is always replaced, never appended twice, **re-running is safe** (this is called *idempotent*).
6. **Data-quality gate:** run `sql/tests`. **If a test fails, the pipeline stops here**, so marts and reports never show bad data.
7. **Refresh marts.** Prices are never changed automatically.
8. **Generate the monthly risk report** (PDF) in `reports/monthly/`: key numbers, expected and actual claims, and a watch list
   of airlines and busy airports that lost money. (The first plan was a list of routes that changed tier. Routes have too few
   flights a month to judge, so Phase 7 replaced it.)
9. **Log** every step to `logs/`, and on failure write a clear error summary.

**Power BI:** without a Service account, scheduled refresh isn't possible. After a run, open the PBIP in Power BI Desktop
and click **Refresh**. That's one manual click, and the automated report covers everything else.

## 6. Phases
1. Setup · 2. Discovery · 3. Ingestion & modeling · 4. Analysis · 5. Power BI · 6. Insights memo · 7. Automation · 8. Portfolio packaging
