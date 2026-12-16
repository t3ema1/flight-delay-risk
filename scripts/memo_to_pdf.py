"""Turn the insights memo into a one-page PDF.

Usage:  python scripts\\memo_to_pdf.py

reports/insights_memo.md is the only source: edit that file, then run this again.
"""
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.pipeline.pdf import markdown_to_pdf  # noqa: E402

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    markdown_to_pdf(ROOT / "reports" / "insights_memo.md")
