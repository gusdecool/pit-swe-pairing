# Feed report

## Request

Convert the notebook `src/feed/feed.ipynb` into a Python executable.

Input: the directory of CSV files.

Output:

1. `processed_file.csv`: date and sum of fires per day.
2. `file_missing_date.csv`: the missing CSV files.
3. `date_missing.csv`: the dates that are missing because no file has data for them.

Also: unit tests, and an integration test for writing to the file system.

## Rules (same as the notebook)

- One file per day, `fires_YYYY-MM-DD.csv`. A file covers its own day and the 6 days before it.
- Duplicate: same latitude, longitude and `acq_date`. Highest confidence wins; on a tie, the latest file.
- A covered day with no rows has 0 fires. A day no file covers is missing.
- Every date between the first and last file without its own file is a missing file.

## Command

`python -m feed.report INPUT_DIR [--output OUTPUT_DIR]`, output defaults to `output/`.

| File | Columns | Rows |
|---|---|---|
| `processed_file.csv` | `date,sum_fires` | every day; `sum_fires` is empty when missing |
| `file_missing_date.csv` | `date,missing_file,later_files_covering,fires_recovered` | one per missing file |
| `date_missing.csv` | `date,files_that_could_cover` | one per missing day; file names split by `;` |

`fires_recovered` is empty when the data is lost. A file with no rows still has its header line.

Exit code 0 on success. A missing or empty input directory, an unreadable CSV or an unwritable output prints one
`error:` line and exits 1.
