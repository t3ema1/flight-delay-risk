# ✈️ US Flight Delay Risk & Insurance Pricing

> 🚧 Work in progress. Portfolio project: an end-to-end data analysis using SQL Server, Python and Power BI on US DOT flight data.

**Business question:** a (fictional) travel-insurance startup wants to sell flight-delay insurance. Which flights are risky,
how should policies be priced, and how do we keep prices current as conditions change?

**Stack:** Python · SQL Server Express · Power BI Desktop (PBIP) · Windows Task Scheduler

**Data:** [BTS Marketing Carrier On-Time Performance](https://www.transtats.bts.gov/), Jan 2023 → latest month (~28M flights)

See [docs/project_brief.md](docs/project_brief.md) for the questions, definitions and architecture.

## Setup
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
```
Install SQL Server 2025 Express and ODBC Driver 18 (steps in `docs/setup_sql_server.md`), then create the database:
```powershell
.venv\Scripts\python scripts\check_db_connection.py
.venv\Scripts\python scripts\setup_database.py
.venv\Scripts\python scripts\backfill_load.py 2023-01 2026-09
.venv\Scripts\python -m src.analysis.price_tiers
```
Then open `powerbi/FlightRisk.pbip` in Power BI Desktop and click **Refresh**.

## Every month
```powershell
.venv\Scripts\python -m src.pipeline.run_monthly
```
This looks for a new month, loads and checks it, and writes a one-page risk report in `reports/monthly/`. To let Windows run it
every Monday, use `scripts\schedule_monthly.ps1`.
