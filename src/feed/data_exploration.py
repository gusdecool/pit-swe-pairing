"""Print every row of every download in data/feed. Run with `python -m feed.data_exploration`."""

from feed.feed_v2 import load_downloads


def main() -> None:
    """Print all rows, repeats included, with the date of the file each row came from."""
    rows = load_downloads()
    print(rows.to_string())
    print(f"\n{len(rows)} rows from {rows.downloaded.nunique()} files with data")


if __name__ == "__main__":
    main()
