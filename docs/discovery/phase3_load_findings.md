# Phase 3 findings: loading 45 months (Jan 2023 – Sep 2026)

Generated detail: `docs/discovery/consistency_report.md` (monthly totals, carrier coverage, airport codes).

## Result
- **28,420,378 flights** in `core.fact_flights`, 45 of 45 months, no missing months, every month passed all blocking tests.
- Database size **1.8 GB** (fact table 1.2 GB with columnstore compression, about 43 bytes per flight). The Express limit is 50 GB.
- Load time about 55 s per month; the full backfill takes about 40 minutes.

## Source-data problems the quality gate caught
| Month | Problem | Resolution |
|---|---|---|
| 2023-05, 2025-09 | Flight departed, never arrived, not cancelled or diverted (1 row each) | New status `unknown`: neither on-time nor a claim. Warning test `unknown_outcome_rare` |
| 2024-08 | Flight with no operating flight number (Frontier MIA→ATL, normal flight) | Staging accepts NULL; core stores `0` = missing. Warning test `flight_number_present` |
| 2026-01 | Same flight number/origin/time with two destinations, both cancelled (Frontier 3237 JFK→CVG and JFK→LAS, likely a re-route) | **Destination added to the natural key.** Both rows kept. Warning test `same_flight_two_destinations` |
| 2023-11, 2024-07, 2026-07 | 1–2 late flights where delay causes don't add up | Accepted. Warning only |

Each of these was a single row in ~600k. A pipeline without tests would have loaded them silently or crashed without explanation.

## Changes over time (needed for Phases 4–5)
| Finding | Evidence | Implication |
|---|---|---|
| **Airport code changed** | AirportID 14027 was **PBI** (2023-01 → 2026-07) and **DJT** from 2026-08 | Keying airports by `AirportID` keeps the history together. Dashboards should show the current code and mention the old one |
| **Spirit (NK)** stops appearing after 2026-05 | 41 of 45 months | Can't price a carrier with no current data; exclude it from the launch |
| **Hawaiian (HA)** stops appearing after 2025-12 | 36 months | Its flights likely continue under Alaska (AS). Treat AS before/after 2026 with care |
| **Air Wisconsin (ZW)** stops operating after 2025-04 | 28 months | Regional operator only; no pricing impact |
| No gaps inside any carrier's active period | `gaps_inside_range = 0` for all | Monthly series are continuous |

## Seasonality: a first look at Q1/Q5
- Claim rate by month ranges from **0.89% (Nov 2023) to 6.66% (Jan 2026)**, a 7x spread. Season matters a lot for pricing.
- Every **July** is among the worst months (5.1%–5.8%), and so are winter-storm months (Jan 2024 5.9%, Jan 2026 6.7%, cancellations up to 4.8%).
- **October–November** are consistently the calmest (0.9%–1.8%).
