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
