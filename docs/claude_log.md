# Claude Evaluation Log

How well Claude handled each phase of a realistic data-analysis project.
My review comes first. After it, each entry says what was asked, what Claude did, and what had to be corrected.

## My review
**Rating: 4 out of 5.** Very good, but I had to check and correct some things.

**What Claude did well**
- It built the database, the dashboard and the scripts much faster than I could alone.
- It found traps in the data, such as missing values that are really claims.
- It recalculated numbers a second way and found some of its own mistakes.
- It explained the analysis in plain words when I asked.

**What I had to question or correct**
- **Too complicated:** some charts and explanations were too technical at first, such as Q3 and Q4.
- **A wrong conclusion:** it said price tiers beat one flat price. My question showed that they didn't.
- **Wrong wording:** the memo blamed November's loss mainly on the flight cuts. The review I asked for found that they explain
  only about half of the rise.

**What I decided**
- Everything had to be clear to non-technical people.
- I removed the airport page from the dashboard, because it repeated other charts.
- I left monthly price updates out of the memo, because they were hard to explain and worth little.

## Phase 1: Setup (2026-12-09)
- **Asked:** set up the project environment.
- **Claude did:** checked installed tools; noticed C: has only 12.7 GB free and moved the project to D:; found an existing
  flight project and asked about the overlap; confirmed the BTS download URL and the publication lag (latest = Sep 2026);
  created the repo skeleton, CLAUDE.md, .gitignore, requirements and the project brief.
  Found that SQL Server 2025 Express raised the database limit to 50 GB and recommended it. I installed SQL Server and ODBC Driver 18
  following Claude's guide (they need admin rights). Claude then verified the connection, created the `FlightRisk` database
  (SIMPLE recovery, files on D:) with schemas stg/core/mart/ops, created `.env`, and installed the VS Code mssql extension.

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

## Phase 4: Analysis (2026-12-09)
- **Asked:** answer Q1–Q5.
- **Claude did:** built an enriched analysis view, a cached aggregate-query layer and a shared chart style; produced
  11 charts and result tables. Fitted a binomial GLM (logistic regression on aggregated cells) for risk drivers, built
  4 pricing tiers, and back-tested them on a held-out year. Decomposed the latest year's risk increase.
- **Self-corrections:** chart titles written before seeing the data were wrong twice (Florida vs Washington airports;
  "9 of 12" vs 8 of 12 months). Claude caught both when reviewing its output and changed titles to be computed
  from the data. It also replaced a guessed "98% of flights" with the computed 99.8%. It overturned its own Phase 2
  hypothesis that partner-operated flights are riskier (the model shows no effect once time and airport are controlled).
- **Revision after user feedback:** the Q3 charts (deviance share, odds ratios on a log scale) were too technical for a
  non-technical reader, and one title left out the second-biggest factor. Q3 was re-presented as "like-for-like claim
  chance" in plain percentages (partial dependence from the same model), in 4 new charts. The technical tables moved to an
  appendix. A cancellation-reasons chart was added to Q2, and an overstated Q2 title was corrected.
- **Portfolio review (user request):**
  - Main report cut from 15 to 11 charts. Removed: four-line seasonality, claim rate by hour, cause share by month,
    like-for-like airport (duplicates). Moved the partner chart to the appendix.
  - Added a claim-trend chart and a loss-ratio chart.
  - Replaced jargon in labels: NAS, carrier, pp, training/test years.
  - Added city names to airport codes, and fixed an overlapping legend and a text-encoding slip.
  - Verified the Nov 2025 spike against news sources: FAA flight cuts at 40 airports during the shutdown.
  - Rewrote the findings report in plain language, with key terms, recommendations and limits.
- **Trend adjustment removed (user request):** it was hard to explain, and its check was circular (the trend was measured
  on the same year it was tested on). Replaced with a simpler recommendation: re-check prices every month.
- **Wrong conclusion found through a user question:** Claude had reported that tiers "beat" a flat price (71% vs 79% loss
  ratio). The user asked why. Claude recalculated with exact prices and found 79% for both: the gap came from rounding
  prices up to .99. Chart and report were corrected to show the real benefit: each risk group pays for
  its own claims.
- **Q4 re-checked against the brief (user request):** the report never directly answered "would we have made money?" or
  said which flights get which price. Added two charts (tiers by month, money per policy) and dollar totals. Moved the
  flat-price chart to the detailed results. Found that the recommended 4-factor pricing had never been tested (the
  back-test used 7 factors); tested it, and the result is almost the same. Updated the Q4 method line in the brief to
  match what was done.
- **Honesty points:** reported a modest AUC (0.63), flagged that both tiered and flat prices miss the loss-ratio target
  because of the 28% trend, labelled the trend adjustment as in-sample, and marked the Nov 2025 explanation as unverified.

## Phase 5: Power BI dashboard (2026-12-12)
- **Asked for:** a five-page Power BI dashboard covering Q1-Q5, with a price finder.
- **What Claude did:** saved the price tiers and a flight summary in SQL Server, then wrote the Power BI model
  (6 tables, 41 formulas in the first version) and five pages as PBIP files. Opened it in Power BI Desktop, refreshed it and checked each page.
- **Problems found and fixed:**
  - The first data source took over 6 minutes to read, because SQL Server sorted all 28M flights. Replaced with a stored
    summary table that each monthly load updates.
  - Four formulas failed on first opening: `Before` is a reserved word in DAX.
  - Money labels showed wrong text ("$923,688.1,,M"), and the page titles were cut off.
  - With LaGuardia selected, a headline named an airline that doesn't fly there as the lowest. Found by testing filters.
- **Checks:** figures recalculated from the raw flights match Power BI (cards, airlines, months, hours, tiers, airport
  rises, 26,270 price finder combinations). September 2026 was re-loaded to test the changed loader; totals were identical.
- **Portfolio review (user request, 2026-12-13):** the user asked for six things: readable for non-technical people, a clear
  business objective, key figures visible at once, every chart answering a business question, useful filters and
  drill-downs, and risks that are easy to spot. What was missing and what changed:
  - Page 1 never mentioned insurance or money. It now asks "Can we sell flight-delay insurance and make money?", and every
    key figure is compared with the target or the year before.
  - Added a "What needs attention" panel, warning colors, a chart of claims against what the prices assumed, the money
    kept per airline, and an airport watch list. This brought out risks the first version hid: the cheapest tier keeps
    only $9 of every $100, and LaGuardia and JFK lost money over the whole year.
  - Added a page with one airport's details (Drill through, removed later, see below), hours inside time of day (Drill down)
    and a Clear filters button.
  - Fixed text that became wrong when filtered. For example, the page said weather is the main reason for cancellations,
    which is not true for Delta, Alaska or JetBlue.
  - The new figures were checked against the raw flights again, and unusual selections (tiny airports, an airline that
    doesn't serve the airport) were tested.
- **User decision (2026-12-15):** removed the Airport details page, because it repeated charts from other pages and was hard
  to explain. Choosing an airport in the filter tells the same story on the other pages. Testing that showed a cut-off
  list when more than 6 months lost money; it now names only the worst month. The dashboard has 5 pages and 65 formulas.
- **User decision:** Power BI connects to the local SQL Server without encryption, because both are on the same PC.

## Phase 6: Insights memo (2026-12-15)
- **Asked for:** a one-page memo for the Head of Pricing and the Head of Product.
- **What Claude did:** calculated new prices, a replay of the year with regular updates, and where to launch
  (`src/analysis/recommendations.py`), then wrote `reports/insights_memo.md` and its PDF (`scripts/memo_to_pdf.py`).
- **Corrected:** Claude first suggested $4.99 for the cheapest tier. Rebuilding the whole price list gave a better answer:
  $3.99, $6.99, $10.99 and $16.99.
- **User decision:** left regular price updates out of the memo, because they were hard to explain and worth little.
- **Checks:** every number in the memo was recalculated from the raw flights with separate code and another library. All matched.
- **Review (user request):** the numbers were right, but some wording was not. The memo said November lost money "mainly" because
  of the flight cuts, which explain under half of the rise. It also spoke of "customers leaving" a product that has not
  launched, and did not say that the $40 is an estimate. All fixed.

## Phase 7: Monthly automation (2026-12-16)
- **Asked for:** one command that loads a new month and writes a risk report, and a weekly schedule.
- **What Claude did:** the report (`src/pipeline/monthly_report.py`), the command (`src/pipeline/run_monthly.py`), 16 tests
  (`tests/`) and the schedule script (`scripts/schedule_monthly.ps1`).
- **Changed from the brief:** a watch list of airports and airlines that lost money, instead of routes that changed price tier.
- **User question that improved the report:** why values were missing for September 2025. A note now explains it under the table.
- **Checks:** September's numbers matched a separate calculation from the raw flights. A broken September file was refused and the
  database did not change; the good file then loaded. These tests left two "failed" rows for 2026-09 in `ops.load_log`.
- **Problems found by testing:** the lock against two runs at once was not released after a run, and a bad month needed two
  pages. Both fixed.
- **Not tested:** loading a brand-new month from the BTS site, because the site refused the connection that day.

## Phase 8: Portfolio packaging (2026-12-16)
- **Asked for:** a project that a visitor understands in two minutes, ready for GitHub.
- **What Claude did:** the README with dashboard pictures, a sample monthly report, the license and a tidy-up.
- **User decisions:** which GitHub account to use, hiding the email address, and keeping private notes off GitHub.
- **Checks:** a clean copy of the uploaded files had no broken links and no private details, and all 16 tests passed in it.
- **Problem found and fixed:** Microsoft Edge started to return before the PDF was written, which would have stopped the next monthly
  report. The code now waits for the finished file, with two new tests.
