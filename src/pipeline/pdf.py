"""Print Markdown or HTML files as PDF with Microsoft Edge (installed with Windows, so nothing extra is needed)."""
from __future__ import annotations

import logging
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import markdown

log = logging.getLogger(__name__)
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


def wait_for_pdf(path: Path, seconds: float = 90) -> bytes:
    """Return the finished PDF. Edge can return before the file is written, so wait for its end mark."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            data = path.read_bytes()
            if data.rstrip().endswith(b"%%EOF"):
                return data
        except OSError:          # not there yet, or still being written
            pass
        time.sleep(0.2)
    raise TimeoutError(f"Microsoft Edge did not write the PDF within {seconds:.0f} seconds")


def print_html(page: Path, pdf: Path, pages: int) -> Path:
    """Print an HTML file to pdf. Fails if it doesn't have exactly this number of pages."""
    edge = next((p for p in EDGE_PATHS if p.exists()), None)
    if edge is None:
        raise FileNotFoundError("Microsoft Edge was not found")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        printed = Path(tmp) / "page.pdf"
        # a separate profile folder, so it also works while Edge is open
        subprocess.run([str(edge), "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}\\profile",
                        "--no-pdf-header-footer", f"--print-to-pdf={printed}", page.as_uri()],
                       check=True, timeout=90, capture_output=True)
        found = len(re.findall(rb"/Type\s*/Page\b", wait_for_pdf(printed)))
        if found != pages:
            raise ValueError(f"{pdf.name} must have {pages} page(s), but it has {found}")
        shutil.copyfile(printed, pdf)        # fails with a clear error if the old PDF is open in another program
    log.info("wrote %s (%.0f KB)", pdf.name, pdf.stat().st_size / 1024)
    return pdf


def markdown_to_pdf(source: Path) -> Path:
    """Write source.pdf next to source.md. Fails if the text needs more than one page."""
    text = source.read_text(encoding="utf-8")
    title = text.splitlines()[0].lstrip("# ")
    body = markdown.markdown(text, extensions=["tables", "sane_lists"])
    html = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>'
            f'<base href="{source.parent.as_uri()}/"><style>{CSS}</style></head><body>{body}</body></html>')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(html, encoding="utf-8")
        return print_html(page, source.with_suffix(".pdf"), pages=1)
