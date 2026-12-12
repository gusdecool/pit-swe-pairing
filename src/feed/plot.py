"""Draw the month and quarter results as a self-contained HTML page (no plotting library)."""

from pathlib import Path

import pandas as pd

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
QUARTERS = ["Q1", "Q2", "Q3", "Q4"]
STYLE = """body { font:14px system-ui, sans-serif; color:#0b0b0b; background:#fcfcfb; margin:24px; max-width:900px }
.bars { display:flex; gap:6px; align-items:flex-end; height:200px }
.bars div { flex:1; display:flex; flex-direction:column; justify-content:flex-end; align-items:center; height:100% }
.bars i { width:100%; background:#2a78d6; border-radius:4px 4px 0 0 }
table { border-collapse:separate; border-spacing:2px }
td, th { width:44px; height:30px; text-align:center; font-weight:400 }
td.sig { outline:2px solid #0b0b0b; font-weight:700 }"""


def bars(table: pd.DataFrame, labels: list[str]) -> str:
    """Return a bar chart of the average total per period."""
    means = table.mean()
    return '<div class="bars">' + "".join(
        f'<div title="{label}: {value:.1f} fires on average">{value:.0f}'
        f'<i style="height:{85 * value / means.max():.1f}%"></i>{label}</div>'
        for label, value in zip(labels, means)) + "</div>"


def color(rho: float) -> str:
    """Return the cell style for a correlation: red positive, blue negative, grey around zero."""
    pole = (227, 73, 72) if rho > 0 else (42, 120, 214)
    mix = [round(240 + (channel - 240) * min(abs(rho), 1)) for channel in pole]
    return f"background:rgb({mix[0]},{mix[1]},{mix[2]});color:{'#fff' if abs(rho) > 0.65 else '#0b0b0b'}"


def heatmap(rho: pd.DataFrame, p: pd.DataFrame, labels: list[str]) -> str:
    """Return the correlation matrix as a colored table; outlined cells pass the corrected significance test."""
    rows = ["<tr><th></th>" + "".join(f"<th>{label}</th>" for label in labels) + "</tr>"]
    for i, label in enumerate(labels):
        cells = []
        for j, other in enumerate(labels):
            value, pvalue = rho.iat[i, j], p.iat[i, j]
            if i == j:
                cells.append("<td></td>")
                continue
            mark = ' class="sig"' if pvalue < 0.05 else ""
            cells.append(f'<td{mark} style="{color(value)}" title="{label} / {other}: rho {value:.2f}, '
                         f'adjusted p {pvalue:.3f}">{value:.1f}</td>')
        rows.append(f"<tr><th>{label}</th>{''.join(cells)}</tr>")
    return f"<table>{''.join(rows)}</table>"


def write_report(history: dict, out: Path) -> None:
    """Write the season bar charts and correlation heatmaps to one HTML file."""
    month, quarter = history["month"], history["quarter"]
    years = f"{month['table'].index.min()} to {month['table'].index.max()}"
    sections = []
    for name, part, labels in (("month", month, MONTHS), ("quarter", quarter, QUARTERS)):
        sections.append(f"<h2>Average fires per {name}</h2>{bars(part['table'], labels)}"
                        f"<h2>Correlation between {name}s across years</h2>{heatmap(part['rho'], part['p'], labels)}")
    out.parent.mkdir(exist_ok=True)
    out.write_text(f"""<!doctype html><meta charset="utf-8"><title>Fire seasonality</title><style>{STYLE}</style>
<h1>Long-term fire history by month and quarter, {years}</h1>
<p><strong>This page does not use the 2026 download files in data/feed.</strong> Those cover only about three months,
too short to compare months or quarters across years. The source is data/fire/daily_fire_counts.csv (November 2016 to
October 2026); only complete calendar years are used.</p>
<p>In the tables, red means two periods rise and fall together across years,
blue means they move in opposite directions. Outlined cells pass the significance test (adjusted p below 0.05).
With only {len(month['table'])} years, weak relationships cannot be detected.</p>
{"".join(sections)}""", encoding="utf-8")
