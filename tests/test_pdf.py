"""Tests for the PDF printing: Edge can return before the file is ready."""
import threading
import time

import pytest

from src.pipeline.pdf import wait_for_pdf


def test_waits_until_the_pdf_is_complete(tmp_path):
    pdf = tmp_path / "late.pdf"

    def write_slowly():
        time.sleep(0.3)
        pdf.write_bytes(b"%PDF-1.4 half")
        time.sleep(0.5)
        pdf.write_bytes(b"%PDF-1.4 whole %%EOF\n")

    writer = threading.Thread(target=write_slowly)
    writer.start()
    assert b"whole" in wait_for_pdf(pdf, seconds=10)
    writer.join()


def test_clear_error_when_no_pdf_arrives(tmp_path):
    with pytest.raises(TimeoutError, match="did not write the PDF"):
        wait_for_pdf(tmp_path / "never.pdf", seconds=0.5)
