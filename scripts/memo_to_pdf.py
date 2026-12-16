"""Turn the insights memo into a one-page PDF.

Usage:  python scripts\\memo_to_pdf.py

reports/insights_memo.md is the only source: edit that file, then run this again. Microsoft Edge prints the page.
"""
from __future__ import annotations

import logging
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "reports" / "insights_memo.md"
EDGE_PATHS = [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
              Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")]
CSS = """
@page { size: A4; margin: 11mm 16mm 9mm; }
body { font: 9.3pt/1.36 "Segoe UI", sans-serif; color: #191919; margin: 0; }
h1 { font-size: 15.5pt; line-height: 1.2; margin: 0 0 3pt; }
h2 { font-size: 11pt; color: #1757ac; margin: 8pt 0 2pt; }
p { margin: 0 0 4.5pt; } ul, ol { margin: 0 0 4pt; padding-left: 15pt; } li { margin-bottom: 1.5pt; }
table { border-collapse: collapse; width: 100%; margin: 3pt 0 5pt; }
th, td { border-bottom: 0.6pt solid #d5d5d5; padding: 2.5pt 6pt; text-align: center; }
th:first-child, td:first-child { text-align: left; } th { color: #555; font-weight: 600; }
img { display: block; width: 74%; margin: 2pt auto 0; }
hr { border: 0; border-top: 0.6pt solid #d5d5d5; margin: 5pt 0 3pt; } hr ~ p { font-size: 7.6pt; color: #555; margin: 0; }
"""
log = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    edge = next((p for p in EDGE_PATHS if p.exists()), None)
    if edge is None:
        raise FileNotFoundError("Microsoft Edge was not found")
    text = SOURCE.read_text(encoding="utf-8")
    title = text.splitlines()[0].lstrip("# ")
    body = markdown.markdown(text, extensions=["tables", "sane_lists"])
    html = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>'
            f'<base href="{SOURCE.parent.as_uri()}/"><style>{CSS}</style></head><body>{body}</body></html>')
    pdf = SOURCE.with_suffix(".pdf")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page, printed = Path(tmp) / "memo.html", Path(tmp) / "memo.pdf"
        page.write_text(html, encoding="utf-8")
        # a separate profile folder, so it also works while Edge is open
        subprocess.run([str(edge), "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}\\profile",
                        "--no-pdf-header-footer", f"--print-to-pdf={printed}", page.as_uri()],
                       check=True, timeout=90, capture_output=True)
        pages = len(re.findall(rb"/Type\s*/Page\b", printed.read_bytes()))
        if pages != 1:
            raise ValueError(f"the memo must fit on one page, but it has {pages}")
        shutil.copyfile(printed, pdf)        # fails with a clear error if the old PDF is open in another program
    log.info("wrote %s (%.0f KB)", pdf.relative_to(ROOT), pdf.stat().st_size / 1024)


if __name__ == "__main__":
    main()
