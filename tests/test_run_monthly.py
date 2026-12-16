"""Does the monthly run do the right thing when something goes wrong? No database or internet needed: both are faked."""
from __future__ import annotations

import zipfile

import pandas as pd
import pyodbc
import pytest
import requests

from src.pipeline import download, run_monthly


class World:
    """A pretend database, BTS site and report folder."""

    def __init__(self, tmp_path, latest: str = "2026-09", published: tuple[str, ...] = (), reports: tuple[str, ...] = ("2026-09",)):
        self.tmp_path, self.latest, self.published, self.reports = tmp_path, latest, set(published), set(reports)
        self.loaded: list[str] = []
        self.downloads: list[str] = []
        self.site_error: Exception | None = None
        self.load_error: Exception | None = None
        self.report_error: Exception | None = None

    def is_published(self, year: int, month: int) -> bool:
        if self.site_error:
            raise self.site_error
        return f"{year}-{month:02d}" in self.published

    def download_month(self, year: int, month: int, force: bool = False):
        assert force, "a new month must always be downloaded fresh"
        self.downloads.append(f"{year}-{month:02d}")

    def local_path(self, year: int, month: int):
        return run_monthly.ROOT / "data" / "raw" / "bts" / f"test_only_{self.tmp_path.name}_{year}_{month:02d}.zip"

    def load_month(self, month: str) -> None:
        if self.load_error:
            raise self.load_error
        self.loaded.append(month)

    def write_report(self, month: str) -> None:
        if self.report_error:
            raise self.report_error
        self.reports.add(month)


@pytest.fixture
def world(tmp_path, monkeypatch):
    w = World(tmp_path)
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "old.parquet").write_text("old result")
    for name in ("is_published", "download_month", "local_path", "load_month", "write_report"):
        monkeypatch.setattr(run_monthly, name, getattr(w, name))
    monkeypatch.setattr(run_monthly, "open_database", object)
    monkeypatch.setattr(run_monthly, "close_database", lambda conn: None)
    monkeypatch.setattr(run_monthly, "latest_loaded_month", lambda conn: w.latest)
    monkeypatch.setattr(run_monthly, "has_report", lambda month: month in w.reports)
    monkeypatch.setattr(run_monthly, "CACHE_DIR", cache)
    monkeypatch.setattr(run_monthly, "LOG_FILE", tmp_path / "run.log")
    monkeypatch.setattr(run_monthly, "WAIT_SECONDS", 0)
    monkeypatch.setattr(pd.Timestamp, "now", classmethod(lambda cls, tz=None: pd.Timestamp("2027-03-10")))
    return w


def test_nothing_new(world):
    assert run_monthly.run() == []
    assert world.loaded == [] and world.downloads == []
    assert (world.tmp_path / "cache" / "old.parquet").exists()


def test_one_new_month_is_loaded_and_reported(world):
    world.published = {"2026-10"}
    assert run_monthly.run() == ["2026-10"]
    assert "2026-10" in world.reports
    assert not list((world.tmp_path / "cache").glob("*.parquet")), "old query results must be cleared"


def test_catches_up_in_order_and_crosses_the_year(world):
    world.published = {"2026-10", "2026-11", "2026-12", "2027-01"}
    assert run_monthly.run() == ["2026-10", "2026-11", "2026-12", "2027-01"]


def test_never_asks_for_a_month_that_is_not_over(world):
    world.latest, world.reports, world.published = "2027-02", {"2027-02"}, {"2027-03"}
    assert run_monthly.run() == []


def test_failed_check_means_no_report(world):
    world.published, world.load_error = {"2026-10"}, RuntimeError("Blocking data-quality tests failed: all_days_present")
    with pytest.raises(run_monthly.NeedsAttention, match="not loaded.*all_days_present.*still ends at 2026-09"):
        run_monthly.run()
    assert "2026-10" not in world.reports


def test_site_down_is_not_the_same_as_nothing_new(world):
    world.site_error = download.SiteUnavailable("the BTS site did not answer")
    with pytest.raises(run_monthly.NeedsAttention, match="did not answer.*browser"):
        run_monthly.run()


def test_site_down_but_the_file_was_saved_by_hand(world):
    world.site_error = download.SiteUnavailable("the BTS site did not answer")
    path = world.local_path(2026, 10)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("x.csv", "a")
    try:
        assert run_monthly.run() == ["2026-10"]          # November can't be checked, but this run did its job
        assert "2026-10" in world.reports
    finally:
        path.unlink()


def test_missing_report_is_written_by_the_next_run(world):
    world.published, world.report_error = {"2026-10"}, RuntimeError("the PDF is open in another program")
    with pytest.raises(run_monthly.NeedsAttention, match="2026-10 is loaded, but its report failed"):
        run_monthly.run()
    world.latest, world.report_error = "2026-10", None
    run_monthly.run()
    assert "2026-10" in world.reports


def test_sql_server_stopped(monkeypatch):
    def refuse():
        raise pyodbc.OperationalError("08001", "server not found")
    monkeypatch.setattr(run_monthly, "connect", refuse)
    with pytest.raises(run_monthly.NeedsAttention, match="Start the service"):
        run_monthly.open_database()


def test_exit_codes(world):
    assert run_monthly.main() == 0
    world.site_error = download.SiteUnavailable("down")
    assert run_monthly.main() == 1


@pytest.mark.parametrize("status, kind, answer", [(200, "application/x-zip-compressed", True), (404, "text/html", False),
                                                  (200, "text/html", False)])
def test_is_published(monkeypatch, status, kind, answer):
    reply = requests.Response()
    reply.status_code, reply.headers["Content-Type"] = status, kind
    monkeypatch.setattr(download.requests, "head", lambda *a, **k: reply)
    assert download.is_published(2026, 10) is answer


@pytest.mark.parametrize("status", [403, 500, 503])
def test_unclear_answer_is_an_error(monkeypatch, status):
    reply = requests.Response()
    reply.status_code = status
    monkeypatch.setattr(download.requests, "head", lambda *a, **k: reply)
    with pytest.raises(download.SiteUnavailable, match=str(status)):
        download.is_published(2026, 10)
