# US Flight Delay Risk & Insurance Pricing

**Can a startup sell flight-delay insurance and make money?** A customer pays a few dollars and receives $100 if the flight is
cancelled, diverted or 3+ hours late. I used 28.4 million US flights to find out which flights are risky and what to charge.

**The answer: yes, but not at the first prices I tested.** On a year the prices had never seen, the insurer would have kept $29
of every $100 collected, and the target was $40. I recommend raising prices by $1 to $2 and launching in the West first.

📄 [One-page memo](reports/insights_memo.md) · 📊 [Full analysis](reports/analysis/phase4_findings.md) · 🗓️ [Sample monthly report](reports/sample_monthly_report_2026-09.pdf)

![Dashboard overview: the insurer keeps $29 of every $100 collected](docs/images/dashboard_1_overview.png)

*The company is fictional. The flight data is real: US Bureau of Transportation Statistics, January 2023 to September 2026.*

## What I found
1. **The month matters most.** Comparing similar flights, July and January lead to a claim about **5 times** as often as November.
   The airline, the airport and the time of day come next.
2. **Flying got riskier.** Claims rose from 3.1 to **4.0 per 100 flights** in a year, mostly because more flights were cancelled.
3. **Surprises lose money, not risk.** July is risky, but its prices were high enough. November 2025 was expected to be safe,
   then the government ordered flight cuts and bad weather added to them: it lost **$0.8 million**.

## What I recommend
| | Why |
|---|---|
| **Raise all four prices by $1 to $2** (from $2.99–$14.99 to $3.99–$16.99) | If the latest year repeats, the insurer keeps $40 of every $100 instead of $29 |
| **Launch in the West first** | It is the only region that beat the $40 target in both years tested: $54, then $46 |

![Only the West beat the target in both years](reports/figures/memo_launch_regions.png)

## How the prices work
1. A statistical model (logistic regression) estimates the chance of a claim from four facts known before the flight: **month,
   departure time, airline and departure airport**.
2. Flights are sorted from safest to riskiest and split into **four price tiers**.
3. Price = expected claims ÷ 0.60, so the plan is to pay out $60 of every $100 and keep $40.
4. The prices use two years of data and are tested on the **next** year, which the model never saw.

## The dashboard
Five Power BI pages, each answering one question. Click a picture to enlarge it.

| Which flights are risky? | Why do flights go wrong? |
|---|---|
| ![Claim rates by airline, airport, month and time of day](docs/images/dashboard_2_where_and_when.png) | ![Delay causes by hour and cancellation reasons by month](docs/images/dashboard_3_why.png) |
| **What should we charge?** | **Do the prices still work?** |
| ![Price finder and price tiers](docs/images/dashboard_4_pricing.png) | ![Expected and actual claims, and months that lost money](docs/images/dashboard_5_monitoring.png) |

## How it works
```mermaid
flowchart LR
    A[Government data<br/>one file a month] --> B[Staging<br/>raw copy]
    B --> C{15 data<br/>checks}
    C -- fail --> X[Month cancelled<br/>nothing changes]
    C -- pass --> D[Star schema<br/>28.4M flights]
    D --> E[Summary views]
    E --> F[Power BI<br/>dashboard]
    E --> G[Python<br/>analysis and prices]
    E --> H[Monthly risk<br/>report PDF]
```
- **SQL Server** stores and checks the flights. New to star schemas? [Follow one real flight](docs/data_walkthrough.md) through the
  tables, or read the [data model](docs/data_model.md).
- **Python** loads the data, builds the prices and writes the reports.
- **Power BI** shows the results. The report is saved as text files, so every change is visible in Git.
- **One command a month** looks for new data, loads it, checks it and writes a one-page report. 18 tests cover what happens when
  something goes wrong, such as a broken file or a website that is down.

## What this project can't tell you
- **How many people would buy.** There is no customer data, so the memo recommends a small price test.
- **What next year brings.** The $40 is an estimate that assumes the latest year repeats. With 10% more claims, it would be $34.
- **Profit.** All money figures are before staff, marketing and other costs, and assume one policy per flight.

## Run it yourself
You need Windows, Python 3.12, SQL Server 2025 Express and ODBC Driver 18 ([setup steps](docs/setup_sql_server.md)). The data is
about 1.5 GB to download and is not included here.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python scripts\check_db_connection.py
.venv\Scripts\python scripts\setup_database.py
.venv\Scripts\python scripts\backfill_load.py 2023-01 2026-09
.venv\Scripts\python -m src.analysis.price_tiers
```
Then open `powerbi/FlightRisk.pbip` in Power BI Desktop and click **Refresh**.

Every month after that:
```powershell
.venv\Scripts\python -m src.pipeline.run_monthly
```

## What's in each folder
| Folder | Contents |
|---|---|
| [`reports/`](reports) | The memo, the analysis results, the charts and a sample monthly report |
| [`powerbi/`](powerbi) | The dashboard |
| [`sql/`](sql) | Tables, loading procedures, views and the data checks |
| [`src/`](src) | Python code: `pipeline` loads the data, `analysis` answers the questions |
| [`docs/`](docs) | The [project brief](docs/project_brief.md), data guides and the AI log |

## How I used AI
I built this with Claude Code as an assistant. I chose the direction, questioned the results and decided what to keep. For example,
I removed a dashboard page that repeated others, and asked for a review that found a wrong claim in the memo.
The [AI log](docs/claude_log.md) shows what it did in each phase and what had to be corrected.

## License
The code is under the [MIT License](LICENSE). The flight data comes from the US Bureau of Transportation Statistics.
