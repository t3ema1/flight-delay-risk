# CLAUDE.md: Flight Delay Risk & Insurance Pricing

Project memory for Claude Code. Keep this file short and current. The full project brief is in `docs/project_brief.md`.

## What this project is
Portfolio project. We are the first data analyst at a fictional travel-insurance startup that is launching
flight-delay insurance. We use US DOT / BTS on-time data (Jan 2023 → latest month) to measure delay risk,
design price tiers, build a Power BI dashboard and automate a monthly risk report.
Stakeholders: Head of Pricing, Head of Product. Business questions Q1–Q6 are in `docs/project_brief.md`.

## Stack
- Windows 10, PowerShell, VS Code
- Python 3.12, virtual environment in `.venv` (run `.venv\Scripts\python`)
- SQL Server 2025 Express (instance `localhost\SQLEXPRESS`, database `FlightRisk`, Windows authentication)
  - Express limits: 50 GB per database, ~1.4 GB buffer memory. Use compact types and columnstore compression.
  - Database files live on D:. C: has little free space, so never put data there.
- Power BI Desktop only (no Service account). The report is saved as **PBIP** in `powerbi/`, never .pbix
- Automation: Windows Task Scheduler → `python -m src.pipeline.run_monthly`

## Folder layout
- `data/raw/bts/`: monthly BTS ZIPs, kept zipped and never edited. `data/raw/lookups/`: carriers, airports
- `sql/staging|core|marts|tests/`: numbered DDL/DML scripts (`01_...sql`) run in order
- `src/pipeline/`: ingestion and orchestration. `src/analysis/`: reusable analysis functions
- `reports/monthly/`: generated monthly risk reports. `logs/`: pipeline logs
- `docs/`: brief, data dictionary, decisions, `claude_log.md`

## Data source
- **Marketing Carrier** file (decided in Phase 2; it has 10% more flights than the Reporting Carrier file, plus the brand):
  `https://transtats.bts.gov/PREZIP/On_Time_Marketing_Carrier_On_Time_Performance_Beginning_January_2018_{YYYY}_{M}.zip`
  (M has no leading zero). About 33 MB zipped, ~630k flights per month. Published about 2 months after month end.
- Discovery results: `docs/discovery/findings_2026_09.md`. Column meanings: `docs/data_dictionary.md`.

## Known data traps: always handle these
- Two carriers per flight: **marketing** (brand on the ticket, used for pricing) and **operating** (who flies it; ~33% differ).
  Always say which one is meant.
- `DivAirportLandings = 9` = returned to origin (then cancelled, or flew late with all delay causes = 0).
- Times are local `hhmm` integers; `2400` exists; flights cross midnight; airports are in different time zones.
- Cancelled/diverted flights have NULL arrival delay. **Never drop them silently**: they are claims.
- Delay-cause minutes are only filled when ArrDelay >= 15.
- Join airports on the stable `AirportID`, not the IATA code (codes do change: AirportID 14027 was PBI, then DJT from 2026-08).
- Natural key = date + operating carrier + operating flight number + origin + **destination** + scheduled departure
  (re-routed flights can repeat the rest). Missing flight number is stored as 0.
- Carriers come and go: Spirit (NK) ends 2026-05, Hawaiian (HA) 2025-12, Air Wisconsin (ZW) 2025-04.
- Avoid fan-out joins; state the grain of every table and query.

## Business definitions (single source of truth)
- **On-time**: arrival delay < 15 min (official DOT definition). Cancelled/diverted are not on-time.
- **Flight status**: completed / cancelled / diverted / **unknown** (rare BTS records with no outcome: not cancelled,
  not diverted, no arrival). Unknown is neither on-time nor a claim.
- **Claim event**: arrival delay >= 180 min OR cancelled OR diverted. Threshold is a business assumption and must stay configurable.
- **Claim rate** = claim events / scheduled flights.
- **Expected payout per policy** = claim rate × payout amount.
- **Premium** = expected payout / target loss ratio (default loss ratio 0.60).

## Pipeline (built in Phase 3; details in docs/data_model.md)
- `python scripts\setup_database.py` creates or updates all SQL objects. `python -m src.pipeline.load_month YYYY-MM` loads one month.
- Staging uses BULK INSERT from a temp CSV in data/processed (row-by-row pyodbc inserts were ~15x slower).
- Core load + tests in `sql/tests/` run in ONE transaction; any `error` test rolls the month back.
- `scripts\db_report.py` shows the load log, test results and table sizes.

## Analysis (Phase 4)
- Summary: `reports/analysis/phase4_findings.md` (written for non-technical readers; keep it that way).
  Interview talking points: `docs/interview_notes.md` (private: git-ignored, never commit or publish it). Modules in `src/analysis/` (q1_q2, q3_q4, q5); charts in `reports/figures/`.
- Pull aggregates via `src/analysis/data.py` (`aggregate()` on `mart.v_flights_enriched`, cached as Parquet in
  data/processed/analysis_cache). Never load raw flights into pandas.
- Pricing scope = active brands only (`is_active_brand = 1`). Train Oct 2023–Sep 2025, test Oct 2025–Sep 2026.
- Chart style in `src/analysis/charts.py` (validated palette, fixed series order). Chart titles state the finding, and
  must be computed from the data or checked against it.

## Power BI (Phase 5)
- Open `powerbi/FlightRisk.pbip`. Five pages: Overview, Where and when, Why, Pricing, Monitoring. The PBIP files are the
  source: the user may edit in Desktop, so read the files before changing them, and close Desktop first.
- For one airport, use the Departure airport filter (synced on every page except Pricing). The user removed a separate airport page on purpose.
- Power BI reads only the `mart.pbi_*` views. `mart.flight_summary` is refreshed by every monthly load; after
  `core.usp_refresh_claim_flag`, also run `EXEC mart.usp_refresh_flight_summary` (all months).
- `python -m src.analysis.price_tiers` saves the 4-factor price tiers used by the dashboard. Totals differ slightly from
  the Phase 4 report, which used 7 factors ($42.7M vs $42.8M collected).
- Measures are in table `Flights`. `Before` and `Average` are reserved in DAX: don't use them as variable names.
- Page titles are questions. Headlines and notes are formulas, so they must stay true under any filter. Colors: orange =
  above average risk or below target, red = losing money, blue = fine.
- Report-level filter: `Still flying = Yes` (8 airlines).

## Insights memo (Phase 6)
- `reports/insights_memo.md` is the source; `python scripts\memo_to_pdf.py` makes the PDF (keep it to one page). Numbers come from
  `python -m src.analysis.recommendations`. The user left regular price updates out of the memo on purpose.

## Monthly automation (Phase 7)
- `python -m src.pipeline.run_monthly` = check BTS, load, test, write `reports/monthly/risk_report_YYYY-MM.pdf`; log in
  `logs/run_monthly.log`. Tests: `python -m pytest tests`. Schedule: `scripts/schedule_monthly.ps1` (ask the user before turning it on).
- The report reads the `mart.pbi_*` views, must fit on one page, and never changes prices. Watch list rule: lost money that month.
  Money rows show "–" for months the prices were built on.
- BTS/DOT sites refused this PC's connection on 2026-12-16. Don't work around it: the user can save the ZIP by hand.

## GitHub (Phase 8)
- Published on the account `t3ema1`, with a noreply commit email. Check `gh auth status` before any push.
- README pictures of the dashboard are in `docs/images/`: take them again after a visible change to the report.
- `reports/sample_monthly_report_2026-09.pdf` is a copy of a generated report; the other monthly reports stay out of Git.
- Edge can return before a PDF is written: always print through `src/pipeline/pdf.py`, which waits for it.

## Conventions
- SQL: schemas `stg`, `core`, `mart`; snake_case; every script can be re-run safely (idempotent).
- Python: type hints, logging (no print in pipeline code), config read from `.env` via python-dotenv.
- Loads are incremental by month: delete-and-reload a month so re-runs never duplicate data.
- Never commit data, `.env`, or the database. Secrets live only in `.env`.
- After each phase, add an entry to `docs/claude_log.md`.
