# Data model & loading pipeline

Database: `FlightRisk` on SQL Server 2025 Express (`localhost\SQLEXPRESS`). All objects are created by
`scripts/setup_database.py`, which runs the scripts in `sql/` in order. Every script is safe to re-run.

## Layers
| Schema | Purpose | Objects |
|---|---|---|
| `stg` | One BTS month, as-is (51 selected columns, original names) | `stg.flights`, `stg.carrier_ref`, `stg.airport_ref` |
| `core` | Clean star schema, all months | `fact_flights`, `dim_carrier`, `dim_airport`, `dim_route`, `dim_date`, procedures `usp_load_month`, `usp_refresh_claim_flag` |
| `mart` | Business-ready views for Power BI and reports | `v_monthly_kpis_by_brand` (more in Phases 4–5) |
| `ops` | Pipeline config, run log and data-quality results | `config`, `load_log`, `dq_results` |

## Star schema
```
                     dim_date (date_key)
                          │
dim_carrier ──(mkt_carrier_id)──┐  │  ┌──(origin_airport_id)── dim_airport
dim_carrier ──(op_carrier_id)───┤  │  ├──(dest_airport_id)──── dim_airport
                                fact_flights
                                   │
                              dim_route (route_id)
```
- **fact_flights**: one row per scheduled flight leg (~630k per month). Clustered **columnstore** index, so it's compressed
  (~38 bytes/row) and fast for aggregations. Contains delays, disruption flags, delay causes and the derived
  business flags `is_on_time`, `is_claim`, `is_partner_operated`, `returned_to_origin`.
- **dim_carrier** is used twice (a "role-playing dimension"): once as the **brand** (marketing carrier, for pricing) and once as
  the **operator** (who flies the plane). Names and types come from `data/reference/carriers.csv`.
- **dim_airport** is keyed by the stable BTS `AirportID`. It's enriched with name, coordinates and IANA time zone from
  the `airportsdata` package, and has a `region` (Contiguous US / Alaska / Hawaii / US Territories).
- **dim_route**: directional origin → destination with distance band.
- **dim_date**: calendar 2018–2030 with weekday/weekend and season.

## Time handling
BTS times are local `hhmm` integers. `crs_dep_local` = flight date + scheduled time; `actual_dep_local` = `crs_dep_local + dep_delay`.
This handles departures after midnight and the `2400` value without parsing `DepTime`.
Arrival datetimes are not computed, because no business question needs them (and crossing time zones would need
the airport time zones, which are stored in `dim_airport` if ever required).

## Loading one month (`python -m src.pipeline.load_month YYYY-MM`)
1. Download the ZIP if it's missing (`src/pipeline/download.py`).
2. Read the 51 needed columns. **Fail** if any expected column is missing (protects against a BTS format change) or any date
   falls outside the month.
3. Write a temporary CSV and `BULK INSERT` it into `stg.flights` (~15 s per month; row-by-row inserts took 4 min).
4. Refresh the reference tables (carrier names, airport time zones).
5. **In one transaction:** `core.usp_load_month` (update dimensions, delete the month from the fact table, insert it again), then the
   data-quality tests in `sql/tests/`. If any `error` test fails, **everything rolls back**, so core never holds a bad month.
6. Record the run in `ops.load_log` and every test result in `ops.dq_results`.

Re-running a month replaces it, so a re-run never duplicates rows (the load is *idempotent*).

## Data-quality tests (`sql/tests/`)
| Test | Severity | Checks |
|---|---|---|
| row_count_matches_staging | error | No rows lost or duplicated between stg and core |
| natural_key_unique | error | One row per flight leg |
| no_orphan_keys | error | Every fact row joins to all its dimensions |
| claim_flag_consistent | error | `is_claim` matches the business rule exactly |
| completed_have_arrival_delay | error | Only cancelled/diverted flights may lack an arrival delay |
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

Current state: 45 months, 28.4M flights, database 1.8 GB. See `docs/discovery/phase3_load_findings.md`.

## Useful commands
```powershell
.venv\Scripts\python scripts\setup_database.py               # create/update all objects
.venv\Scripts\python -m src.pipeline.load_month 2026-09       # load one month
.venv\Scripts\python scripts\backfill_load.py 2023-01 2026-09 # load a range (skips months already loaded)
.venv\Scripts\python scripts\db_report.py 2026-09             # load log, test results, sizes, KPIs
.venv\Scripts\python scripts\check_consistency.py             # cross-month checks -> docs/discovery/consistency_report.md
```
