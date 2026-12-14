"""Draw the month and quarter results as a self-contained HTML page (no plotting library)."""

from pathlib import Path

import pandas as pd

STYLE = """body { font:14px system-ui, sans-serif; color:#0b0b0b; background:#fcfcfb; margin:24px; max-width:640px }
.bars { display:flex; gap:12px; align-items:flex-end; height:200px }
.bars div { flex:1; display:flex; flex-direction:column; justify-content:flex-end; align-items:center; height:100% }
.bars i { width:100%; max-width:96px; background:#2a78d6; border-radius:4px 4px 0 0 }
table { border-collapse:collapse; margin-top:12px }
td, th { padding:4px 14px 4px 0; text-align:right; border-bottom:1px solid #e4e3df;
  font-variant-numeric:tabular-nums }"""


def section(name: str, table: pd.DataFrame) -> str:
    """Return the chart of detections per day and the figures behind it for one kind of period."""
    top = table.per_day.max()
    chart = "".join(
        f'<div title="{period}: {row.per_day:.2f} per day">{row.per_day:.2f}'
        f'<i style="height:{85 * row.per_day / top:.1f}%"></i>{period}</div>'
        for period, row in zip(table.index, table.itertuples()))
    rows = "".join(
        f"<tr><th>{period}</th><td>{row.days_with_data} of {row.calendar_days}</td><td>{row.detections}</td>"
        f"<td>{row.per_day:.2f}</td></tr>"
        for period, row in zip(table.index, table.itertuples()))
    head = f"<tr><th>{name}</th><th>days with data</th><th>detections</th><th>per day</th></tr>"
    return f'<h2>Detections per day, by {name}</h2><div class="bars">{chart}</div><table>{head}{rows}</table>'


def write_report(feed: dict, out: Path) -> None:
    """Write the month and quarter charts and their tests to one HTML file."""
    out.parent.mkdir(exist_ok=True)
    out.write_text(f"""<!doctype html><meta charset="utf-8"><title>Fire detections by month</title>
<style>{STYLE}</style>
<h1>Fire detections by month and quarter</h1>
<p>Source: the download files in data/feed. Each detection is counted once. Bars show detections per day with data,
so that months with fewer days can be compared.</p>
<p><strong>No correlation between months or quarters can be measured from this data.</strong> That needs the same
months or quarters in several years, and the feed holds about three months: the last 6 days of 2025 and most of the
first quarter of 2026.</p>
<ul>
<li>Do January, February and March differ in daily count? No clear difference
(p = {feed['daily_by_month'].pvalue:.2f}).</li>
<li>Does the daily count rise or fall over time? rho = {feed['trend'].statistic:.2f},
p = {feed['trend'].pvalue:.2f}.</li>
</ul>
{section("month", feed["month"])}
{section("quarter", feed["quarter"])}""", encoding="utf-8")
