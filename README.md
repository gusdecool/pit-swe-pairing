# Fire exercise

Thanks for joining the pairing session! Please set this up **before** the
interview. It takes about 2 minutes.

## Setup

You need **Python 3.12** (check with `python3 --version`).

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[test]"
pytest
```

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[test]"
pytest
```

You should see **2 passed**. If not, tell us before the interview and we
will help.

## In the session

- You will get 2 short problems and pick one. You don't need to prepare.
- You drive, we pair with you. Use any tools you like, including AI.
- Ask us anything: we play the analyst who knows the data.
- Python 3.12 with pytest, numpy, pandas and scipy. No other libraries.

## What is here

- `src/feed/`, `tests/feed/`, `data/feed/`: problem 1.
- `src/fire/`, `tests/fire/`, `data/fire/`: problem 2.

All data is made up.

## Feed report

```bash
python -m feed.report data/feed --output output
```

Writes `processed_file.csv` (fires per day), `file_missing_date.csv` (missing daily files) and `date_missing.csv`
(days with no data) to the output directory. The rules are in `docs/specs/feed.md`.
