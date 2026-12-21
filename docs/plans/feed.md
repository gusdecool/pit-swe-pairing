# Feed Report Implementation Plan

> **For agentic workers:** use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** A command that turns a feed directory into three report CSV files.

**Architecture:** `src/feed/report.py` reuses the loader and constants of `feed/feed_v2.py`. `build_report` is pure
over the directory's contents; `write_report_files` does the writing.

**Tech Stack:** Python 3.12, pandas, pytest.

**Spec:** `docs/specs/feed.md`

## Global Constraints

- No new dependency. Lines at most 120 characters.

## Review Focus

- Input directory with no `fires_*.csv`: clear error, no output files.
- Every file header-only: clear error, not a traceback.
- A badly named file such as `fires_x.csv`: clear error.
- Output path is a file or a read-only directory: clear error.
- No missing files or days: the two reports hold only the header.

---

### Task 1: Feed report command with tests

**Files:**
- Create: `src/feed/report.py`, `tests/feed/test_report.py`, `tests/feed/test_report_integration.py`
- Modify: `README.md`, `.gitignore`

**Interfaces:**
- Produces: `build_report(feed_dir: Path) -> dict[str, pd.DataFrame]` keyed by output file name,
  `write_report_files(tables, out_dir: Path) -> list[Path]`, `main(argv: list[str] | None = None) -> int`.

- [x] **Step 1:** Write unit and integration tests for the rules and the Review Focus; run them and see them fail.
- [x] **Step 2:** Implement `src/feed/report.py`; run `pytest` until it passes.
- [x] **Step 3:** Run on `data/feed`; the numbers must match the notebook (215 fires, 9 files, 3 days).
- [x] **Step 4:** Add the command to `README.md`, ignore `output/`, commit and push.
