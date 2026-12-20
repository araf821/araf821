"""The plate as a live image: drawn on every request, so its clock and weather are always current."""
import datetime as dt
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import contributions  # noqa: E402
import light  # noqa: E402
import themes  # noqa: E402
import weather  # noqa: E402

REPO = "https://raw.githubusercontent.com/araf821/araf821"
DATA = f"{REPO}/master/assets/data.json"
POOL = ThreadPoolExecutor(8)


def saved():
    """What the scheduled refresh last saved, or the copy we shipped with if GitHub can't be reached."""
    try:
        with urllib.request.urlopen(DATA, timeout=3) as r:
            return json.load(r)
    except (OSError, ValueError, HTTPException):
        return json.loads((ROOT / "assets" / "data.json").read_text())


@lru_cache(maxsize=32)
def filmed(name):
    """A loop of light the scheduled refresh baked. A name always holds the same loop, so fetch it only once."""
    with urllib.request.urlopen(f"{REPO}/light/{name}", timeout=1.5) as r:
        loop = r.read()
    if loop[4:12] != b"ftypavis" or len(loop) > 1_000_000:
        raise ValueError(f"{name} is not a loop we can show")
    return loop


def lit(svg, look, palette, now):
    """Add the sky and square glow when their loops are available."""
    sky, sky_loop, loop = light.sky_for(look, now), None, None
    try:
        if sky:
            sky_loop = (ROOT / "skies" / sky).read_bytes()
    except OSError as e:
        print(f"no sky: {e!r}")
    try:
        loop = POOL.submit(filmed, light.name(light.recipe(svg, palette, sky))).result(timeout=2)
    except Exception as e:
        print(f"no glow: {e!r}")
    if sky_loop or loop:
        try:
            return light.dress(svg, palette, sky if sky_loop else None, sky_loop, loop)
        except Exception as e:
            print(f"no light: {e!r}")
    return svg


def draw():
    stats, reading = POOL.submit(saved), POOL.submit(weather.now, tries=1, timeout=3)
    data, now = stats.result(), reading.result()
    t = dt.datetime.now(ZoneInfo("America/Toronto"))
    look = themes.look_for(now, t.date()) if now else data["look"]
    days = {d: n for d, n in data["days"].items() if d <= t.date().isoformat()}
    secs = t.hour * 3600 + t.minute * 60 + t.second + t.microsecond / 1e6
    theme = themes.compose(look)
    return lit(contributions.render(days, data["total"], look, theme, now, secs), look, theme["palette"], now)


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
