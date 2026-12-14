#!/usr/bin/env python3
"""Turn a directory of daily fire CSV files into three reports.

Run with `python -m feed.report INPUT_DIR [--output OUTPUT_DIR]`. The rules are in docs/specs/feed.md.
"""

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from feed.feed_v2 import DTYPES, WINDOW_DAYS, download_date, load_downloads

KEY = ["latitude", "longitude", "acq_date"]


def file_name(day: date) -> str:
    """Return the name of the file downloaded on a day."""
    return f"fires_{day:%Y-%m-%d}.csv"


def build_report(feed_dir: Path) -> dict[str, pd.DataFrame]:
    """Return the three report tables, keyed by output file name.

    Raises ValueError when the directory holds no usable feed.
    """
    downloads = [download_date(path) for path in sorted(feed_dir.glob("fires_*.csv"))]
    if not downloads:
        raise ValueError(f"no fires_YYYY-MM-DD.csv files in {feed_dir}")
    rows = load_downloads(feed_dir)
    absent = set(DTYPES) - set(rows.columns)
    if absent:
        raise ValueError(f"missing columns: {', '.join(sorted(absent))}")
    if rows.empty:
        raise ValueError(f"no detections in any file of {feed_dir}")

    # Keep one row per coordinate and date: the highest confidence, then the latest file.
    fires = rows.sort_values(["confidence", "downloaded"]).drop_duplicates(KEY, keep="last")

    # Count per day, then blank the days that no file covers.
    days = [day.date() for day in pd.date_range(fires.acq_date.min(), max(downloads))]
    covering = pd.Series([sum(0 <= (d - day).days < WINDOW_DAYS for d in downloads) for day in days], index=days)
    counts = pd.to_datetime(fires.acq_date).dt.date.value_counts().reindex(days, fill_value=0).astype("Int64")
    counts[covering == 0] = pd.NA

    # List the dates between the first and last file that have no file of their own.
    gaps = [day.date() for day in pd.date_range(min(downloads), max(downloads)) if day.date() not in downloads]
    lost = [day for day in days if covering[day] == 0]

    return {
        "processed_file.csv": pd.DataFrame({"date": [f"{day}" for day in days], "sum_fires": counts.array}),
        "file_missing_date.csv": pd.DataFrame({
            "date": [f"{day}" for day in gaps],
            "missing_file": [file_name(day) for day in gaps],
            "later_files_covering": [covering[day] for day in gaps],
            "fires_recovered": pd.array([counts[day] for day in gaps], dtype="Int64"),
        }),
        "date_missing.csv": pd.DataFrame({
            "date": [f"{day}" for day in lost],
            "files_that_could_cover": [
                ";".join(file_name(day + timedelta(days=n)) for n in range(WINDOW_DAYS)) for day in lost],
        }),
    }


def write_report_files(tables: dict[str, pd.DataFrame], out_dir: Path) -> list[Path]:
    """Write each table to a CSV file in the directory, creating it if needed, and return the paths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, table in tables.items():
        paths.append(out_dir / name)
        table.to_csv(paths[-1], index=False)
    return paths


def main(argv: list[str] | None = None) -> int:
    """Build and write the reports. Returns the exit code."""
    parser = argparse.ArgumentParser(prog="python -m feed.report", description="Report on a directory of fire CSVs.")
    parser.add_argument("input_dir", type=Path, help="directory holding fires_YYYY-MM-DD.csv files")
    parser.add_argument("-o", "--output", type=Path, default=Path("output"), help="output directory (default: output)")
    args = parser.parse_args(argv)

    # A bad feed or an unwritable output ends in one readable line, not a traceback.
    try:
        tables = build_report(args.input_dir)
        paths = write_report_files(tables, args.output)
    except (OSError, ValueError) as error:
        print(f"error: {type(error).__name__}: {error}", file=sys.stderr)
        return 1

    for path, table in zip(paths, tables.values()):
        print(f"{path}: {len(table)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
