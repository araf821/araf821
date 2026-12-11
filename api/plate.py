"""The plate as a live image: drawn on every request, so its clock and weather are always current."""
import datetime as dt
import json
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import contributions  # noqa: E402
import themes  # noqa: E402
import weather  # noqa: E402

DATA = "https://raw.githubusercontent.com/araf821/araf821/master/assets/data.json"


def saved():
    """What the scheduled refresh last saved, or the copy we shipped with if GitHub can't be reached."""
    try:
        with urllib.request.urlopen(DATA, timeout=3) as r:
            return json.load(r)
    except (OSError, ValueError):
        return json.loads((ROOT / "assets" / "data.json").read_text())


def draw():
    data, now = saved(), weather.now(tries=1, timeout=3)
    t = dt.datetime.now(ZoneInfo("America/Toronto"))
    look = themes.look_for(now, t.date()) if now else data["look"]
    days = {d: n for d, n in data["days"].items() if d <= t.date().isoformat()}
    secs = t.hour * 3600 + t.minute * 60 + t.second + t.microsecond / 1e6
    return contributions.render(days, data["total"], look, themes.compose(look), now, secs)


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = draw().encode()
        self.send_response(200)
        self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        # GitHub's image proxy only re-fetches images that say not to cache them
        self.send_header("Cache-Control", "no-cache, no-store, max-age=0, must-revalidate")
        self.end_headers()
        self.wfile.write(body)
