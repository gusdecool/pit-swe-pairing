"""Unit tests for the rules behind the three feed reports."""

import pandas as pd
import pytest

from feed.report import build_report

HEADER = "latitude,longitude,acq_date,acq_time,satellite,confidence,frp,version\n"


def download(folder, day: str, *rows: str) -> None:
    """Write one download file holding the given CSV rows."""
    (folder / f"fires_{day}.csv").write_text(HEADER + "".join(row + "\n" for row in rows))


def row(day: str, latitude: float = -10.1, confidence: int = 90, time: str = "0615") -> str:
    """Return one CSV row for a detection."""
    return f"{latitude},90.2,{day},{time},Terra,{confidence},10.0,6.1NRT"


def sums(tables) -> list:
    """Return the daily sums, with None for a missing day."""
    return [None if pd.isna(n) else int(n) for n in tables["processed_file.csv"].sum_fires]


def test_same_coordinate_and_date_counts_once(tmp_path):
    download(tmp_path, "2026-01-01", row("2026-01-01", time="0615"))
    download(tmp_path, "2026-01-02", row("2026-01-01", time="0700", confidence=40))

    assert sums(build_report(tmp_path)) == [1, 0]


def test_different_coordinates_or_dates_count_separately(tmp_path):
    download(tmp_path, "2026-01-02", row("2026-01-01"), row("2026-01-01", latitude=-10.2), row("2026-01-02"))

    assert sums(build_report(tmp_path)) == [2, 1]


def test_covered_day_without_rows_is_zero_and_uncovered_day_is_missing(tmp_path):
    download(tmp_path, "2026-01-01", row("2026-01-01"))
    download(tmp_path, "2026-01-10")

    tables = build_report(tmp_path)

    assert sums(tables) == [1, None, None, 0, 0, 0, 0, 0, 0, 0]
    assert tables["date_missing.csv"].date.tolist() == ["2026-01-02", "2026-01-03"]
    assert tables["date_missing.csv"].files_that_could_cover.iloc[0].split(";") == [
        f"fires_2026-01-0{day}.csv" for day in range(2, 9)]


def test_missing_files_show_what_later_files_recovered(tmp_path):
    download(tmp_path, "2026-01-01", row("2026-01-01"))
    download(tmp_path, "2026-01-10", row("2026-01-04"))

    missing = build_report(tmp_path)["file_missing_date.csv"]

    assert missing.missing_file.tolist() == [f"fires_2026-01-0{day}.csv" for day in range(2, 10)]
    assert missing.later_files_covering.tolist() == [0, 0, 1, 1, 1, 1, 1, 1]
    assert missing.fires_recovered.isna().tolist() == [True, True] + [False] * 6
    assert missing.fires_recovered.iloc[2] == 1


def test_complete_feed_has_no_missing_files_or_days(tmp_path):
    download(tmp_path, "2026-01-01", row("2026-01-01"))
    download(tmp_path, "2026-01-02")

    tables = build_report(tmp_path)

    assert tables["file_missing_date.csv"].empty
    assert tables["date_missing.csv"].empty


@pytest.mark.parametrize("names, message", [
    ([], "no fires_"),
    (["fires_2026-01-01.csv"], "no detections"),
    (["fires_latest.csv"], "Invalid isoformat"),
])
def test_unusable_feed_is_rejected(tmp_path, names, message):
    for name in names:
        (tmp_path / name).write_text(HEADER)

    with pytest.raises(ValueError, match=message):
        build_report(tmp_path)
