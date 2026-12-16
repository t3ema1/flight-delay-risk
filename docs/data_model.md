# Data model & loading pipeline

Database: `FlightRisk` on SQL Server 2025 Express (`localhost\SQLEXPRESS`). All objects are created by
`scripts/setup_database.py`, which runs the scripts in `sql/` in order. Every script is safe to re-run.

## In short
- **The data moves through three stops.** `stg` is a waiting room for one month, `core` is the clean permanent store, and `mart`
  is the easy-to-read version that reports use. A fourth area, `ops`, keeps the records of every load.
- **`core` is a star schema.** One big table holds what happened (28.4M flights). Four small tables hold the details: airlines,
  airports, routes and dates. Each name is stored once, and each flight keeps only ID numbers.
- **Each flight links to two airlines:** the brand that sold the ticket and the operator that flew the plane. We price by brand,
  because that's the name the customer sees.
- **A month loads completely or not at all.** Fifteen checks run on every load. If a serious one fails, nothing changes.
- **Power BI reads a summary** of about 481,000 rows, not all the flights, so it stays fast.

New here? Read [data_walkthrough.md](data_walkthrough.md) first: it follows one real flight. Sections 3 and 6 below are only
needed if you work on the pipeline.

---

This document explains **how the data is organised** (layers), **how the main tables fit together** (star schema),
and **how a new month gets in** (loading pipeline and quality tests).

---

## 1. Layers: why the data passes through four "rooms"

Raw BTS files are messy: 119 columns with cryptic names, times stored as `hhmm` numbers, two airlines per flight,
codes that change over time. Reports need clean, consistent, fast data. Instead of doing all of that in one
step, the database is split into **layers**. Each layer has one job, and data only moves forward.

```
 BTS ZIP file ──► stg (staging) ──► core (star schema) ──► mart (views) ──► Power BI / Python analysis
   raw CSV         as-is copy        cleaned, all months     ready-made          (reads only mart)
                                                                 answers
                          ops: config, run log, test results (watches every step)
```

A useful analogy is a restaurant kitchen. **stg** is the delivery bay: groceries arrive and are checked, nothing is
cooked. **core** is the pantry: everything is cleaned, labelled and stored on the right shelf. **mart** is the pass:
plates ready to serve. **ops** is the manager's clipboard: what came in, when, and whether it passed inspection.

In SQL Server, each layer is a **schema** (a named folder for tables and views inside one database). That's why every
object name has a prefix: `stg.flights`, `core.fact_flights`, `mart.v_flights_enriched`.

| Layer (schema) | Job | Holds | Lifetime | Who reads it |
|---|---|---|---|---|
| `stg` staging | Land one month of raw data **exactly as BTS sent it** (51 selected columns, original names like `ArrDelayMinutes`), so it can be checked before it touches anything important | `stg.flights`, `stg.carrier_ref`, `stg.airport_ref` | **Emptied and refilled every load** (only one month at a time) | Only the load procedure |
| `core` | The **single source of truth**: cleaned, typed, renamed and enriched data for all months, in a star schema (section 2) | `fact_flights`, `dim_carrier`, `dim_airport`, `dim_route`, `dim_date`; procedures `usp_load_month`, `usp_refresh_claim_flag` | **Permanent**, grows by one month each load | Mart views, quality tests |
| `mart` | **Business-friendly views** that join and label core data so consumers don't repeat the logic. A view stores no data, only a saved query, so it's always up to date | `v_monthly_kpis_by_brand` (one row per month × brand with KPIs), `v_flights_enriched` (one row per flight with all labels joined; used by the Phase 4 analysis). Phase 5 added three small **tables** and the `pbi_*` views for Power BI (section 7) | Views are recomputed every time they're queried; the summary table is refreshed by each monthly load | Power BI, Python analysis |
| `ops` operations | **Run the pipeline and record what happened** | `config` (settings such as claim threshold = 180 min), `load_log` (one row per load attempt: month, rows, status, timing), `dq_results` (one row per quality test per load) | Permanent history | You, `db_report.py`, the future monitoring report |

**Why bother with layers?**
- **Safety:** a broken file stops in `stg`. It never corrupts `core`, which reports depend on.
- **Re-runnable:** because `stg` is just a landing zone, any month can be reloaded from its ZIP at any time.
- **One place for each rule:** the claim definition, the on-time rule and the airline names are computed once, in
  `core`, and not separately in Python, DAX and SQL where they could drift apart.
- **Simple consumers:** Power BI and Python only read `mart`, so they don't need to know about raw BTS quirks.

---

## 2. Star schema: how `core` is organised

### The idea in one sentence
Put the **things you measure** (delays, cancellations, claims) in one big central table, and the **things you
describe them by** (airline, airport, date, route) in small tables around it. Drawn out, it looks like a star.

- **Fact table** = events, measurements, *verbs*. Many rows, mostly numbers and keys. "This flight left 23 minutes late."
- **Dimension table** = context, *nouns*. Few rows, mostly descriptive text. "Airport 12478 is JFK, New York, America/New_York."

```
                               dim_date
                         (date_key: 20260915)
                         year, month, weekday,
                          season, is_weekend
                                  │
      dim_carrier  ── mkt_carrier_id ──┐  │  ┌── origin_airport_id ──  dim_airport
     "the BRAND"   (who sold the ticket)│  │  │  (where it departs)    name, city, state,
                                        ▼  ▼  ▼                         region, time zone
                                   ┌───────────────┐
                                   │ fact_flights  │   one row = one scheduled flight leg
                                   │  28.4M rows   │   delays, cancel/divert flags,
                                   └───────────────┘   cause minutes, is_claim ...
                                        ▲  ▲  ▲
      dim_carrier  ── op_carrier_id ───┘  │  └── dest_airport_id ────  dim_airport
     "the OPERATOR" (who flies the plane) │      (where it arrives)    (same table again)
                                          │
                                      dim_route
                               (ATL-MCO, distance band)
```

### Grain: what exactly is one row?
The **grain** is the most important decision in a star schema. Here, one row of `fact_flights` =
**one scheduled flight leg on one day**: for example, *Delta flight 1234, ATL → MCO, 15 Sep 2026, scheduled 08:05*.
That's about 630,000 rows per month and 28.4M in total.

A flight is identified (its **natural key**) by date + operating airline + operating flight number + origin +
destination + scheduled departure time. The `natural_key_unique` test checks that this combination never appears twice.

### The fact table: `core.fact_flights`
Its columns fall into four groups:

| Group | Examples | What they're for |
|---|---|---|
| **Keys** (pointers to dimensions) | `date_key`, `mkt_carrier_id`, `op_carrier_id`, `origin_airport_id`, `dest_airport_id`, `route_id` | Joining to the dimensions to get names and groupings |
| **Measures** (numbers you sum or average) | `dep_delay_min`, `arr_delay_min`, `taxi_out_min`, `carrier_delay_min`, `weather_delay_min`, `nas_delay_min`, `late_aircraft_delay_min` | Calculating averages, totals and cause shares |
| **Flags** (0/1, summed to give counts and rates) | `is_cancelled`, `is_diverted`, `is_on_time`, `is_claim`, `is_partner_operated`, `returned_to_origin` | `SUM(is_claim) / COUNT(*)` = claim rate. Business rules are computed **once** at load time |
| **Descriptive / audit** | `flight_status` (completed / cancelled / diverted / unknown), `cancellation_code`, `tail_number`, `crs_dep_local`, `load_month`, `loaded_at` | Filtering, debugging, knowing which load wrote the row |

**Columnstore storage.** The table uses a *clustered columnstore index*. A normal table stores data row by row,
like lines in a notebook. A columnstore stores each **column** separately and compresses it, so the `is_claim`
column for 28M flights is a compact block of 0s and 1s. Questions like "claim rate by month" read only the 2–3
columns they need. The result: about 38 bytes per flight on disk (roughly 10x smaller than the CSV) and aggregations
over all 28M rows in seconds. This also keeps the database well under the 50 GB Express limit.

### The dimension tables

| Dimension | One row per | Key | Main attributes | Rows (Sep 2026) |
|---|---|---|---|---|
| `dim_date` | calendar day, 2018–2030 | `date_key` (e.g. `20260915`) | year, quarter, month, month name, `year_month`, weekday (1 = Monday), weekend flag, season | 4,748 |
| `dim_carrier` | airline | `carrier_id` (BTS DOT ID) | IATA code (`DL`), name, type (Network / Low-cost / Ultra-low-cost / Regional), `is_brand`, `is_operator`, first and last month seen | 21 |
| `dim_airport` | airport | `airport_id` (BTS AirportID) | IATA code, name, city, state, region, latitude/longitude, IANA time zone, first and last month seen | 375 |
| `dim_route` | direction of travel (ATL→MCO ≠ MCO→ATL) | `route_id` | origin, destination, `route_code`, distance, `distance_band` (Short < 500 mi, Medium 500–1,499, Long 1,500+) | 7,993 |

**Why each dimension is designed this way:**
- **`dim_carrier` is used twice** (a *role-playing dimension*). Every flight has two airlines. The **brand** sold the
  ticket (e.g. Delta), and the **operator** flew the plane (e.g. Endeavor Air, a Delta Connection partner). The fact
  table has two keys, `mkt_carrier_id` and `op_carrier_id`, and both point to the same carrier table.
  Pricing uses the brand, because that's what a customer sees when buying. `is_partner_operated` = 1 when the two differ.
- **`dim_airport` is also used twice**, as origin and as destination.
- **Stable IDs instead of codes.** Airports are keyed by BTS's numeric `AirportID`, not the 3-letter code, because codes
  can change. In August 2026, Palm Beach changed from PBI to DJT but kept AirportID 14027, so its history stays
  connected. Airlines are keyed by DOT ID for the same reason.
- **`first_seen_month` / `last_seen_month`** show when an airline or airport appeared or disappeared. This is how
  `is_active_brand` in the mart works: Spirit (last seen 2026-05) and Hawaiian (2025-12) are excluded from pricing.
- **`dim_date` is built once** for 2018–2030, so a date never goes missing. Weekday is computed so that
  1 = Monday regardless of server language settings, which matches the BTS convention.

### Why a star schema instead of one big flat table?
- **Smaller and faster:** "Delta Air Lines" is stored once in `dim_carrier`, not 4 million times in the fact table.
- **One place to fix a label:** rename a carrier or add a region in one dimension row, and every report updates.
- **Power BI is designed for it:** its engine and its DAX formulas work best with a star, and the
  relationships map one-to-one onto these tables in Phase 5.
- **Easy questions stay easy:** every business question is "facts, filtered or grouped by some dimensions".

### Example: how a question uses the star
"Claim rate by brand in July 2026":
```sql
SELECT c.carrier_name,
       100.0 * SUM(CAST(f.is_claim AS int)) / COUNT(*) AS claim_pct
FROM core.fact_flights f
JOIN core.dim_carrier c ON c.carrier_id = f.mkt_carrier_id   -- brand role
JOIN core.dim_date    d ON d.date_key   = f.date_key
WHERE d.year_month = '2026-07'
GROUP BY c.carrier_name;
```
In practice, Python reads `mart.v_flights_enriched`, which already contains these joins. Power BI reads the smaller
`mart.pbi_*` views (section 7).

**Integrity without foreign keys.** The tables have no declared foreign-key constraints, because they would slow
down bulk loading into the columnstore. Instead, the `no_orphan_keys` test checks after every load that each fact row
finds its date, both carriers, both airports and its route.

---

## 3. Time handling
BTS times are local-time `hhmm` integers (e.g. `805` = 08:05, `2400` = midnight). `crs_dep_local` = flight date +
scheduled time, and `actual_dep_local` = `crs_dep_local + dep_delay`. Computing the actual time from the delay avoids
mistakes with flights that leave after midnight and with the `2400` value.
Arrival date-times are not computed, because no business question needs them. Crossing time zones would require the
airport time zones, which are already stored in `dim_airport` if that's ever needed.

---

## 4. Loading one month (`python -m src.pipeline.load_month YYYY-MM`)
This is the journey of one month through the layers:

1. **Download** the ZIP if it's missing (`src/pipeline/download.py`).
2. **Read and check the file** in Python, using the 51 needed columns. The load **fails** if any expected column is missing
   (this protects against a BTS format change) or if any date falls outside the month.
3. **Land in `stg`:** write a temporary CSV and `BULK INSERT` it into `stg.flights` (~15 s per month; row-by-row
   inserts took 4 min).
4. **Refresh the reference tables** in `stg`: carrier names and airport time zones.
5. **Move to `core`, in one transaction.** `core.usp_load_month` adds any new airlines, airports and routes to the
   dimensions, deletes that month from the fact table, and inserts it again with all business flags computed.
   Then it runs the data-quality tests in `sql/tests/`. If any **error**-level test fails, **everything rolls back**,
   so `core` never holds a bad month. A *transaction* is all-or-nothing: either every step is kept, or none is.
   The same transaction also refreshes that month in `mart.flight_summary`, so the dashboard's numbers always match
   the flights.
6. **Record the run** in `ops.load_log`, and every test result in `ops.dq_results`.

Because step 5 deletes before inserting, re-running a month replaces it and never duplicates rows. A load that is
safe to repeat like this is called **idempotent**.

### The whole monthly job (`python -m src.pipeline.run_monthly`)
One command finds the next month, loads it with the six steps above, and writes `reports/monthly/risk_report_YYYY-MM.pdf`.

| What happens | What the command does |
|---|---|
| Nothing new is published | Says so and stops |
| Several new months | Loads them one by one, oldest first |
| A serious check fails | Cancels the month, writes no report, and downloads the file again next time |
| The load worked but the report failed | Writes the missing report next time |
| The BTS site doesn't answer | Tries 3 times, then stops with a message. It uses `data/raw/bts/bts_mkt_YYYY_MM.zip` if you saved the file yourself |
| SQL Server is stopped, or another run is still working | Stops with a message. Nothing changes |

Every run is written to `logs/run_monthly.log`. `scripts/schedule_monthly.ps1` makes Windows run it every Monday at 09:00.

## 5. Data-quality tests (`sql/tests/`)
Each test is one SQL file that returns one row: test name, severity, number of failing rows, and details.
**Error** = stop the load and roll back. **Warn** = load it, but record the issue for review.

| Test | Severity | Checks |
|---|---|---|
| row_count_matches_staging | error | No rows lost or duplicated between stg and core |
| natural_key_unique | error | One row per flight leg |
| no_orphan_keys | error | Every fact row joins to all its dimensions |
| claim_flag_consistent | error | `is_claim` matches the business rule exactly |
| completed_have_arrival_delay | error | Only cancelled, diverted or unknown-outcome flights may lack an arrival delay |
| all_days_present | error | Every calendar day of the month has flights |
| no_bts_duplicate_flag | warn | BTS `Duplicate` flag is always 'N' |
| row_count_plausible | warn | 450k–800k flights in the month |
| claim_rate_plausible | warn | Claim rate between 0.5% and 15% |
| carriers_named | warn | Every carrier is in the reference list |
| airports_have_time_zone | warn | Every airport matched the airport reference |
| delay_causes_add_up | warn | Cause minutes = arrival delay for late flights |
| unknown_outcome_rare | warn | Counts records with no outcome (`flight_status = 'unknown'`; first seen 2023-05) |
| same_flight_two_destinations | warn | Same flight number/origin/time with different destinations (re-route; seen 2026-01) |
| flight_number_present | warn | Operating flight number missing in source, stored as 0 (seen 2024-08) |

Current state: 45 months (Jan 2023 – Sep 2026), 28.4M flights, all tests passing, database 1.8 GB.
See `docs/discovery/phase3_load_findings.md`.

## 6. Useful commands
```powershell
.venv\Scripts\python scripts\setup_database.py               # create/update all objects
.venv\Scripts\python -m src.pipeline.run_monthly              # the whole monthly job
.venv\Scripts\python -m src.pipeline.load_month 2026-09       # load one month
.venv\Scripts\python -m src.pipeline.monthly_report 2026-09   # write one month's risk report
.venv\Scripts\python -m pytest tests                          # test the monthly job (no database needed)
.venv\Scripts\python scripts\backfill_load.py 2023-01 2026-09 # load a range (skips months already loaded)
.venv\Scripts\python -m src.analysis.price_tiers              # recalculate and save the price tiers
.venv\Scripts\python scripts\db_report.py 2026-09             # load log, test results, sizes, KPIs
.venv\Scripts\python scripts\check_consistency.py             # cross-month checks -> docs/discovery/consistency_report.md
```

## 7. What Power BI reads (Phase 5)
Power BI doesn't import 28M flights. It reads a summary: one row per **month x airline x departure airport x departure
hour**, about 481,000 rows. Every count and every minute in it can be added up, so rates stay exact.

| Object | What it holds |
|---|---|
| `mart.flight_summary` (table) | The summed-up flights. A table and not a view, because summing 28M flights on every refresh took over 6 minutes; reading the table takes about 4 seconds |
| `mart.price_tier` (table) | The 4 price levels: price, expected claim rate, payout, and the months the prices are based on |
| `mart.price_list` (table) | The tier for each airline x airport x month x time of day (23,616 combinations). Airports outside the 40 busiest share one entry |
| `mart.pbi_flights`, `pbi_date`, `pbi_airline`, `pbi_airport`, `pbi_departure_time`, `pbi_price_tier` (views) | The star schema Power BI imports: one fact and five dimensions |

**When to refresh what**
- New month loaded: the summary updates by itself. Then open `powerbi/FlightRisk.pbip` and click **Refresh**.
- Claim definition changed: run `core.usp_refresh_claim_flag`, then `EXEC mart.usp_refresh_flight_summary;` (all months),
  then `price_tiers`, then refresh Power BI.
- New prices: run `price_tiers`, then refresh Power BI.

**The report covers the 8 airlines still flying**, through one filter on all pages. The all-time claim rate is 3.3% with
or without the two airlines that stopped (Spirit, Hawaiian).
