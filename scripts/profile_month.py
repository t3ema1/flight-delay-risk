"""Profile one BTS month and save the column profile to docs/discovery/.

Usage:  .venv\\Scripts\\python scripts\\profile_month.py 2026-09
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.analysis.profiling import profile, read_bts_zip  # noqa: E402
from src.pipeline.download import local_path  # noqa: E402


def main(month: str) -> None:
    year, mon = (int(x) for x in month.split("-"))
    df = read_bts_zip(local_path(year, mon))
    prof = profile(df)
    out_dir = ROOT / "docs" / "discovery"
    out_dir.mkdir(parents=True, exist_ok=True)
    prof.to_csv(out_dir / f"column_profile_{year}_{mon:02d}.csv", index=False)
    print(f"rows={len(df):,} columns={df.shape[1]} memory={df.memory_usage(deep=True).sum() / 1e6:,.0f} MB")
    with_values = prof[prof["null_pct"] < 100]
    print(f"columns with data: {len(with_values)}   always-empty columns: {(prof['null_pct'] == 100).sum()}")
    import pandas as pd

    with pd.option_context("display.max_rows", 200, "display.width", 250, "display.max_colwidth", 45):
        print(with_values.to_string(index=False))
        print("\nAlways empty:", ", ".join(prof.loc[prof["null_pct"] == 100, "column"]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "2026-09")
