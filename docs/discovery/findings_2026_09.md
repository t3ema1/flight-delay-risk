# Discovery findings: BTS On-Time Performance, September 2026

**Dataset used: BTS Marketing Carrier On-Time Performance** (`bts_mkt_2026_09.zip`, 33.1 MB ZIP → 314 MB CSV).
Scripts: `scripts/profile_month.py`, `scripts/check_traps.py`, `scripts/compare_mkt_vs_reporting.py`.
Full column profile: `docs/discovery/column_profile_2026_09.csv`.

## Why we switched from the Reporting Carrier file
We first profiled the *Reporting Carrier* file, then compared it with the *Marketing Carrier* file for the same month:

| | Reporting Carrier file | **Marketing Carrier file** |
|---|---|---|
| Flights | 570,266 | **630,177** (+59,912, +10.5%) |
| Airlines | 12 operating | 8 brands (marketing) + 18 operating |
| Airports / routes | 353 / 5,786 | 367 / 6,073 |
| Brand on the ticket | ❌ | ✅ |

- **Every flight in the Reporting file is in the Marketing file** (570,265 of 570,266 match on date + operating carrier + flight number + origin + scheduled time).
- The 59,912 extra flights are operated by smaller regional airlines that are **not in the Reporting file at all**:
  Endeavor (9E), Piedmont (PT), GoJet (G7), Horizon (QX), Mesa (YV), CommuteAir (C5).
- The Reporting file would therefore have **missed 10% of flights**, all of them regional partner flights, and these have
  different risk. An earlier hypothesis that "Endeavor stopped reporting" was wrong: it was missing from that file, not from the data.
- Customers buy insurance for the brand on their ticket, so **we price by marketing carrier** and use the operating carrier to explain why.

## Size and shape
- **630,177 flights**, 119 columns (32 always empty), 664 MB in pandas memory.
- ~45 months ≈ **28M rows**. Load only the needed columns with compact types.

## Headline numbers (September 2026)
| Metric | Value |
|---|---|
| On-time (arrival < 15 min late), completed flights | 77.5% |
| Cancelled | 0.90% (5,691) |
| Diverted | 0.31% (1,966) |
| Arrived 3h+ late | 1.53% |
| **Claim rate** (3h+ late OR cancelled OR diverted) | **2.75%** |
| Delay minutes by cause | Late aircraft 41.7% · Carrier 29.3% · NAS 24.2% · Weather 4.7% · Security 0.1% |
| Flights operated by a partner airline | **33.1%** |

### Brand vs who actually flies the plane
| Brand | Flights | Operated by |
|---|---|---|
| American (AA) | 167,474 | AA 48%, Envoy (MQ) 17%, PSA (OH) 12%, SkyWest (OO) 8%, Republic (YX) 8%, Piedmont (PT) 7% |
| Delta (DL) | 135,459 | DL 63%, Endeavor (9E) 16%, SkyWest 15%, Republic 6% |
| United (UA) | 128,855 | UA 56%, SkyWest 23%, GoJet (G7) 6%, Republic 6%, Mesa (YV) 5%, CommuteAir (C5) 4% |
| Southwest (WN) | 110,610 | WN 100% |
| Alaska (AS) | 43,651 | AS 67%, Horizon (QX) 17%, SkyWest 15% |
| JetBlue (B6), Frontier (F9), Allegiant (G4) | 18,986 / 18,106 / 7,036 | 100% own aircraft |

**Early signal for Q3/Q4:** within the same brand, partner-operated flights can be riskier. Delta's claim rate is 2.11% on its own
aircraft vs 3.03% on partner flights, and United's is 2.88% vs 3.58%. American is the exception (3.64% own vs 3.33% partner).
This is one month only, so it needs confirming across all months.

## Data traps: verified on the Marketing Carrier file
| # | Trap | Evidence | Decision |
|---|---|---|---|
| 1 | **Grain** | Key (date, operating carrier, operating flight number, origin, scheduled departure) is unique. `Duplicate` = 'N' on all rows | One row per flight leg. Use this key for incremental loads and duplicate tests |
| 2 | **NULL delays for cancelled/diverted** | All 7,657 cancelled + diverted flights have NULL `ArrDelay`. No completed flight has a NULL | Keep every row. Claim flag uses the Cancelled/Diverted flags too |
| 3 | **Dropping NULLs hides risk** | Correct claim rate **2.75%** vs naive **1.55%**: risk understated by 44% | Data-quality test: row counts in core = staging |
| 4 | **Delay causes only when ≥ 15 min late** | Filled on exactly the 140,065 rows with `ArrDel15 = 1`. They sum to `ArrDelay` on 99.99% | Cause analysis uses late flights only |
| 5 | **Return to origin (code 9)** *(new)* | 51 flights have `DivAirportLandings = 9` and diversion airport = origin: the plane came back. 39 were then cancelled; 12 (all Southwest) flew later, 124–284 min late, **with all delay causes = 0** | Flag `returned_to_origin`. These count as claims only through cancellation or 3h+ delay (8 of the 12). Add an "unattributed" cause bucket |
| 6 | **hhmm local times** | `2400` in DepTime (53) and ArrTime (264). 14,920 flights scheduled to arrive the next day. 2,697 left after midnight, a day late | Convert to datetimes; `2400` → 00:00 next day; work out the actual date from the delay |
| 7 | **No time zones** | No timezone column; times are local to each airport | Add airport time zones from an external lookup (Phase 3) |
| 8 | **Operating vs marketing carrier** | 33.1% of flights are flown by a partner. SkyWest flies for 4 brands, Republic for 3 | Two carrier dimensions in core: `marketing_carrier` (pricing) and `operating_carrier` (explanation) |
| 9 | **Airport ID vs code** | 1-to-1 within this month (367 ↔ 367) | Join on `AirportID`; re-check across all months in Phase 3 |
| 10 | **US territories** | Puerto Rico, US Virgin Islands and Pacific territories (`TT`) included | Keep them, with a `region` attribute for filtering |
| 11 | **Missing tail numbers** | 794 rows, all cancelled | Harmless |
| 12 | **Thin routes** | 1,287 of 6,073 routes have fewer than 30 flights in the month | Tiers need minimum sample sizes; pool months or fall back to airport-level rates |
| 13 | **Extreme delays** | 48 flights more than 24h late | Real events, so keep them. Use medians and capped averages in charts |
| 14 | **Carrier coverage over time** | Only 8 brands this month. Spirit (NK) and Hawaiian (HA) are absent; Hawaiian is likely reported under Alaska after their merger | Phase 3: check the brand list for every month, so a missing carrier isn't mistaken for "zero delays" |
| 15 | **Mostly-empty code-share columns** | `Originally_Scheduled_Code_Share_*` is filled on only a handful of rows | Drop |
