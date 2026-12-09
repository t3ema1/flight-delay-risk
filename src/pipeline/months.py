"""Small helpers for YYYY-MM month handling."""
from __future__ import annotations

from collections.abc import Iterator


def parse_month(text: str) -> tuple[int, int]:
    year, month = text.split("-")
    y, m = int(year), int(month)
    if not 1 <= m <= 12:
        raise ValueError(f"Invalid month: {text}")
    return y, m


def month_range(start: str, end: str) -> Iterator[tuple[int, int]]:
    """Yield (year, month) from start to end inclusive, e.g. month_range('2023-01', '2023-03')."""
    y, m = parse_month(start)
    end_y, end_m = parse_month(end)
    while (y, m) <= (end_y, end_m):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
