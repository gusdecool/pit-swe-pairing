"""Load every CSV in data/feed with pandas and print it. Run with `python -m feed.data_exploration`."""

from pathlib import Path

import pandas as pd

FEED_DIR = Path(__file__).resolve().parents[2] / "data" / "feed"


def main() -> None:
    """Print all rows of all files, repeats included, with the file each row came from."""
    files = sorted(FEED_DIR.glob("*.csv"))
    # acq_time stays text so that 0301 does not lose its leading zero.
    frames = [pd.read_csv(file, dtype={"acq_time": str}).assign(file=file.name) for file in files]
    data = pd.concat(frames, ignore_index=True)

    # Merge the date and the HHMM time (UTC) into one column, placed first, then sort oldest first.
    merged = pd.to_datetime(data.pop("acq_date") + " " + data.pop("acq_time"), format="%Y-%m-%d %H%M", utc=True)
    data.insert(0, "datetime", merged)
    data = data.sort_values(["datetime", "file"], ignore_index=True)

    print(data.to_string())
    print(f"\n{len(data)} rows from {len(files)} files")


if __name__ == "__main__":
    main()
