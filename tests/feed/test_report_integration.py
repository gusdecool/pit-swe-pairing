"""Run the real command and check what it writes to the file system."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

FEED_DIR = Path(__file__).resolve().parents[2] / "data" / "feed"
OUTPUTS = ["date_missing.csv", "file_missing_date.csv", "processed_file.csv"]
CANNOT_LOCK = os.name == "nt" or os.geteuid() == 0  # chmod does not stop writes there


def run(*args: object) -> subprocess.CompletedProcess:
    """Run `python -m feed.report` with the given arguments."""
    command = [sys.executable, "-m", "feed.report", *map(str, args)]
    return subprocess.run(command, capture_output=True, text=True, check=False)


def test_writes_the_three_files_into_a_new_nested_directory(tmp_path):
    out = tmp_path / "new" / "out"

    result = run(FEED_DIR, "--output", out)

    assert result.returncode == 0, result.stderr
    assert sorted(path.name for path in out.iterdir()) == OUTPUTS
    processed = (out / "processed_file.csv").read_text().splitlines()
    assert processed[0] == "date,sum_fires"
    assert len(processed) == 1 + 95
    assert "2025-12-28,0" in processed
    assert "2026-02-10," in processed
    assert sum(int(line.split(",")[1] or 0) for line in processed[1:]) == 215
    assert len((out / "file_missing_date.csv").read_text().splitlines()) == 1 + 9
    days = (out / "date_missing.csv").read_text().splitlines()[1:]
    assert [line.split(",")[0] for line in days] == ["2026-02-10", "2026-02-11", "2026-02-12"]


def test_a_second_run_overwrites_the_files(tmp_path):
    (tmp_path / "processed_file.csv").write_text("stale\n")

    assert run(FEED_DIR, "--output", tmp_path).returncode == 0
    assert (tmp_path / "processed_file.csv").read_text().startswith("date,sum_fires\n")


def test_missing_input_directory_fails_and_writes_nothing(tmp_path):
    result = run(tmp_path / "nope", "--output", tmp_path / "out")

    assert result.returncode == 1
    assert result.stderr.startswith("error:")
    assert not (tmp_path / "out").exists()


def test_output_path_that_is_a_file_fails_cleanly(tmp_path):
    (tmp_path / "out").write_text("keep me")

    result = run(FEED_DIR, "--output", tmp_path / "out")

    assert result.returncode == 1
    assert result.stderr.startswith("error:")
    assert (tmp_path / "out").read_text() == "keep me"


@pytest.mark.skipif(CANNOT_LOCK, reason="cannot make a directory read-only here")
def test_read_only_output_directory_fails_cleanly(tmp_path):
    out = tmp_path / "locked"
    out.mkdir()
    out.chmod(0o500)
    try:
        result = run(FEED_DIR, "--output", out)
    finally:
        out.chmod(0o700)

    assert result.returncode == 1
    assert result.stderr.startswith("error:")
    assert list(out.iterdir()) == []
