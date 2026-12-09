"""Reusable data-profiling helpers for BTS monthly files."""
from __future__ import annotations

import zipfile
from collections.abc import Callable
from pathlib import Path

import pandas as pd


def read_bts_zip(path: Path, usecols: list[str] | Callable[[str], bool] | None = None) -> pd.DataFrame:
    """Read the single CSV inside a BTS monthly ZIP.

    Codes are read as text so leading zeros and IDs are never mangled into floats.
    """
    with zipfile.ZipFile(path) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        with zf.open(csv_name) as fh:
            df = pd.read_csv(fh, usecols=usecols, low_memory=False)
    # BTS files end every line with a trailing comma, which creates an empty "Unnamed" column.
    return df.loc[:, ~df.columns.str.startswith("Unnamed")]


def profile(df: pd.DataFrame) -> pd.DataFrame:
    """One row per column: type, null %, distinct count, min/max and example values."""
    rows = []
    n = len(df)
    for col in df.columns:
        s = df[col]
        non_null = s.dropna()
        is_num = pd.api.types.is_numeric_dtype(s)
        rows.append(
            {
                "column": col,
                "dtype": str(s.dtype),
                "null_pct": round(100 * (1 - len(non_null) / n), 2) if n else 0.0,
                "distinct": int(non_null.nunique()),
                "min": non_null.min() if is_num and len(non_null) else None,
                "max": non_null.max() if is_num and len(non_null) else None,
                "examples": ", ".join(map(str, non_null.drop_duplicates().head(3).tolist())),
            }
        )
    return pd.DataFrame(rows)
