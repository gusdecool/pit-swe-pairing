"""Rebuild the fire map and serve it on http://127.0.0.1:8000 (this machine only)."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import draw_map

PORT = 8000


def main() -> None:
    """Regenerate the page, then serve the map folder until interrupted."""
    draw_map.main()
    handler = partial(SimpleHTTPRequestHandler, directory=str(draw_map.ROOT / "map"))
    with ThreadingHTTPServer(("127.0.0.1", PORT), handler) as server:
        print(f"Serving http://127.0.0.1:{PORT}  (Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Stopped")


if __name__ == "__main__":
    main()
