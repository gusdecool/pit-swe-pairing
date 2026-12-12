"""Show every unique fire detection from data/feed on an OpenStreetMap map (map/index.html)."""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
KEY = ["acq_date", "acq_time", "satellite", "latitude", "longitude"]
# Lowest FRP in MW, dot color (warm, to stand out on blue water) and legend label.
BINS = [(0, "#f5a623", "under 15 MW"), (15, "#eb6834", "15 to 30 MW"),
        (30, "#c62f2f", "30 to 45 MW"), (45, "#6e0f14", "45 MW and over")]


def load_detections() -> pd.DataFrame:
    """Return one row per detection; the daily files repeat each one for up to 7 days."""
    files = sorted((ROOT / "data" / "feed").glob("fires_*.csv"))
    rows = pd.concat([pd.read_csv(f, dtype={"acq_time": str}) for f in files], ignore_index=True)
    return rows.drop_duplicates(KEY).sort_values(KEY)


PAGE = """<!doctype html><meta charset="utf-8"><title>Fire detections</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
  integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
  integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
<style>
html, body, #map { height:100%; margin:0; font:13px system-ui, sans-serif }
.legend { background:#fff; color:#0b0b0b; padding:8px 12px; border-radius:6px; line-height:1.8 }
.legend i { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:6px }
</style>
<div id="map"></div>
<script>
const fires = __FIRES__, bins = __BINS__;
const map = L.map("map");
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
}).addTo(map);
L.control.scale({ imperial: false }).addTo(map);
for (const f of fires) {
  const color = bins.filter(b => f.frp >= b[0]).pop()[1];
  L.circleMarker([f.latitude, f.longitude], { radius: 6, color: "#fff", weight: 1.5, fillColor: color, fillOpacity: 1 })
    .bindTooltip(`${f.acq_date} ${f.acq_time} UTC, ${f.satellite}<br>${f.latitude}, ${f.longitude}<br>` +
                 `FRP ${f.frp} MW, confidence ${f.confidence}`)
    .addTo(map);
}
map.fitBounds(fires.map(f => [f.latitude, f.longitude]), { padding: [30, 30] });
const legend = L.control({ position: "topright" });
legend.onAdd = () => {
  const box = L.DomUtil.create("div", "legend");
  box.innerHTML = `<b>${fires.length} detections, FRP</b><br>` +
    bins.map(b => `<i style="background:${b[1]}"></i>${b[2]}`).join("<br>");
  return box;
};
legend.addTo(map);
</script>"""


def main() -> None:
    """Write map/index.html with the current detections embedded."""
    df = load_detections()
    page = PAGE.replace("__FIRES__", json.dumps(df.to_dict("records"))).replace("__BINS__", json.dumps(BINS))
    out = ROOT / "map" / "index.html"
    out.write_text(page, encoding="utf-8")
    print(f"{len(df)} detections -> {out}")


if __name__ == "__main__":
    main()
