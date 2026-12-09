# Claude Evaluation Log

How well Claude handled each phase of a realistic data-analysis project.
For each entry: **Asked** → **Claude did** → **Correct?** → **What I had to fix** → **Rating (1–5)**.

## Phase 1: Setup (2026-12-09)
- **Asked:** set up the project environment.
- **Claude did:** checked installed tools; noticed C: has only 12.7 GB free and moved the project to D:; found an existing
  flight project and asked about the overlap; confirmed the BTS download URL and the publication lag (latest = Sep 2026);
  created the repo skeleton, CLAUDE.md, .gitignore, requirements and the project brief.
  Found that SQL Server 2025 Express raised the database limit to 50 GB and recommended it. I installed SQL Server and ODBC Driver 18
  following Claude's guide (they need admin rights). Claude then verified the connection, created the `FlightRisk` database
  (SIMPLE recovery, files on D:) with schemas stg/core/mart/ops, created `.env`, and installed the VS Code mssql extension.
- **Correct?:**
- **What I had to fix:**
- **Rating:**

## Phase 2: Discovery (2026-12-09)
- **Asked:** download one month, profile it, find the data traps.
- **Claude did:** wrote a reusable downloader (`src/pipeline/download.py`) and profiling helpers; downloaded Sep 2026
  (570,266 flights); profiled all 109 columns; tested 9 expected traps with evidence and found 5 new ones (unattributed
  delays, US territories, "diverted then cancelled" code 9, thin routes, carrier list changes). Showed that dropping NULLs
  would understate the claim rate by 43% (1.53% vs 2.68%). Found that BTS publishes a Marketing Carrier dataset and
  recommended switching to it. Wrote the data dictionary with a keep/drop decision for each column.
- **Follow-up (switched to the Marketing Carrier file):** Claude compared both files and found the Marketing file has
  10.5% more flights (59,912 regional-partner flights missing from the Reporting file), which overturned its own earlier
  "carrier stopped reporting" guess. It also traced the 12 unattributed delays to planes that returned to origin (code 9),
  and corrected its first reading of code 9 ("diverted then cancelled"). Early signal: partner-operated Delta/United
  flights have higher claim rates than the airlines' own flights.

## Phase 3: Ingestion & modeling (2026-12-09)
- **Asked:** load all months into SQL Server and build the layers.
- **Claude did:** designed the star schema (fact_flights with columnstore, role-playing dim_carrier, dim_airport with
  time zones, dim_route, dim_date), stored procedure for idempotent monthly loads, 13 data-quality tests run inside the
  load transaction, a run log, and a first mart view. Downloaded 45 months (1.41 GB) in the background.
- **Problems found and fixed by Claude:** (1) the first loader (pyodbc fast_executemany) took 4 min per month; it tested
  and switched to BULK INSERT (55 s per month incl. core load and tests). (2) A logging bug (pandas NaN sent to SQL).
  (3) The quality gate blocked May 2023 because of one BTS record with no outcome (departed, never arrived, not
  cancelled or diverted). Claude added the status `unknown` plus a warning test, and reloaded the month.
  (4) The full load hit two more source problems: a missing flight number (2024-08) and a re-routed flight recorded
  twice (2026-01). Claude investigated both, added destination to the natural key, and added warning tests.
  (5) Its own report showed double the row count (a sizing query bug); it explained and fixed it.
- **Result:** 45 months, 28,420,378 flights, all tests passed, database 1.8 GB. Found an airport code change (PBI → DJT)
  and carriers ending (Spirit, Hawaiian, Air Wisconsin). Claim rate by month ranges from 0.89% to 6.66%.
- **Correct?:**
- **What I had to fix:**
- **Rating:**
- **Correct?:**
- **What I had to fix:**
- **Rating:**
