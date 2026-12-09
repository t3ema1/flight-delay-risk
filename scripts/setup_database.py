"""Create or update all database objects (tables, procedures, views). Safe to re-run.

Usage:  .venv\\Scripts\\python scripts\\setup_database.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.pipeline.db import SCHEMA_SCRIPTS, setup_database  # noqa: E402

if __name__ == "__main__":
    setup_database()
    print("Applied:", *SCHEMA_SCRIPTS, sep="\n  ")
