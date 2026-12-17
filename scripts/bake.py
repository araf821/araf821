"""Films the light on the squares for every look the plate could wear: python scripts/bake.py <folder>

Loops already in the folder are kept, so nothing is filmed twice, and ones no plate needs any more are dropped.

Each light is a fixed shape that only gets brighter and dimmer, so a frame is just brightness x colour x shape added up.
That is one matrix product per year, which numpy does quickly on a machine with no graphics card.
"""
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import av
import numpy as np

import light
import themes
from contributions import HEAD, PITCH, TOP, W, X0, YEAR, render

FRAMES, FPS = 120, 12
TAU = 2 * np.pi
HALF = 8.2   # from a square's corner to its middle


def dice(x, y, z):
    """A steady random number from 0 to 1 for three whole numbers."""
    x, y, z = (np.atleast_1d(v).astype(np.int64).astype(np.uint32) for v in (x, y, z))
    n = (x * np.uint32(1597334673) ^ y * np.uint32(3812015801) ^ z * np.uint32(2798796415)) * np.uint32(1597334673)
    n = (n ^ n >> np.uint32(15)) * np.uint32(2246822519)
    return (n ^ n >> np.uint32(13)) / 4294967295


def smoothstep(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def noise(x, y, z):
    """Smooth random hills through 3D space, from -.5 to .5."""
    x, y, z = np.broadcast_arrays(x, y, z)
    cell = [np.floor(v) for v in (x, y, z)]
    fx, fy, fz = (f * f * f * (f * (f * 6 - 15) + 10) for f in (v - c for v, c in zip((x, y, z), cell)))
    at = lambda i, j, k: dice(cell[0] + i, cell[1] + j, cell[2] + k)
    mix = lambda a, b, f: a + (b - a) * f
    flat = lambda k: mix(mix(at(0, 0, k), at(1, 0, k), fx), mix(at(0, 1, k), at(1, 1, k), fx), fy)
    return mix(flat(0), flat(1), fz) - .5


def swell(x, y, t):
    """A slow unevenness drifting across the card; it fades between two stretches of time so the end meets the start."""
    total, scale, (dx, dy), speed, seed = 0, 1, (1.2, .25), .8, 60
    w = smoothstep(0, 1, t)
    for i in range(3):
        a = noise(x - dx * t, y - dy * t, t * speed + seed + i * 17)
        b = noise(x - dx * (t - 1), y - dy * (t - 1), (t - 1) * speed + seed + i * 17)
        total = total + scale * (a * (1 - w) + b * w) / np.sqrt((1 - w) ** 2 + w * w)
        x, y, dx, dy = 1.6 * x - 1.2 * y, 1.2 * x + 1.6 * y, 1.6 * dx - 1.2 * dy, 1.2 * dx + 1.6 * dy
        scale, speed = scale * .5, speed * 1.35
    return total


def linear(colour):
    v = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def twinkle(t, speed, phase):
    """A sine that fits the loop a whole number of times: once, twice or three times."""
    return np.sin(TAU * (t * (1 + np.floor(speed * 3)) + phase))


def wave(x, y, t, sharp):
    """A bright front that crosses the card once a loop."""
    return np.exp(-(((x + y * .55) / 1900 - t) % 1 - .5) ** 2 * sharp ** 2)


def away(pixels, things):
    """How far along one axis each pixel is from each thing: (things, pixels)."""
    return (pixels - things[:, None]).astype(np.float32)


def add(bright, colours, shapes):
    """Add up lights: (frames, lights) x (lights, 3) x (lights, rows, columns) -> (frames, rows, columns, 3)."""
    n, *size = shapes.shape
    flat = shapes.reshape(n, -1).astype(np.float32)
    return np.stack([(bright * c).astype(np.float32) @ flat for c in colours.T], axis=-1).reshape(len(bright), *size, 3)


def snow_cover(path, x, y):
    """How much of each pixel a snowbank covers: a row of humps on a straight base."""
    left, base = map(float, re.match(r"M([\d.]+),([\d.]+)", path).groups())
    tall, wide = np.array([(float(h), float(w)) for h, w in re.findall(r"q[\d.]+,-([\d.]+) ([\d.]+),0", path)]).T
    ends = left + np.cumsum(wide)
    i = np.searchsorted(ends, x).clip(0, len(ends) - 1)
    along = (x - ends[i]) / wide[i] + 1
    ridge = base - 2 * along * (1 - along) * tall[i]
    cover = ((y[:, None] + 1 - ridge) / 2).clip(0, 1) - ((y[:, None] - 2 - base) / 2).clip(0, 1)
    return cover * ((x > left) & (x < ends[-1]))


def square_light(squares, year, d, t, strung, aurora):
    """Every square glows in its own colour, with a soft edge that reaches well past its neighbours."""
    x, y, power = (np.array([s[i] for s in squares]) for i in (0, 1, 3))
    colour = np.array([linear(s[2]) for s in squares])
    mx, my = x + HALF, y + HALF
    col, row = np.round((x - X0) / PITCH), np.round((y - TOP - HEAD - year * YEAR) / PITCH)
    bright = power * (.8 + .2 * twinkle(t, dice(col, row, year), dice(col, row, year + 9)))
    if strung:   # steadier, so the bulbs do the talking
        near, mid, far, reach = .15, .085, .026, 60
        bright = bright * (.22 + .85 * wave(mx, my, t, 8))
    else:
        near, mid, far, reach = .17, .10, .034, 64
        bright = bright * (.75 * np.maximum(.5 + 1.5 * swell(mx / 210, my / 210, t), 0) + 1.5 * wave(mx, my, t, 9))
    if aurora:   # all but today's square take on some of its green
        green = np.array([.12, 1, .55]) * (colour @ [.3, .5, .2])[:, None] * 1.6
        colour = np.where(power[:, None] > 2.5, colour, colour + (green - colour) * .6)
    return add(bright, colour, (near * np.exp(-d * d / 9) + mid * np.exp(-d / 11) + far * np.exp(-d / 30)) * smoothstep(reach, 14, d))


def bulb_light(bulbs, squares, snow, year, d, px, py, t):
    """The bulbs, and what they light: the squares hanging under them and the snow they lie on."""
    i, x, y = (np.array(v) for v in zip(*((i, x, y) for i, (x, y, _) in bulbs)))
    bulb, colour = (np.array([linear(c) for c in cs]) for cs in ([b[2] for _, b in bulbs], [s[2] for s in squares]))
    chase = .5 + .5 * np.cos(TAU * ((i - i[0]) / 9 - t * 2 + year * .31))
    on = .42 + .85 * chase ** 2 + .30 * (.5 + .5 * twinkle(t, dice(i, 3, 3), dice(i, 4, 4)))
    dx, dy = away(px, x)[:, None], away(py, y)[:, :, None]
    r, near = np.hypot(dx, dy), abs(dx) <= 190
    cast = lambda shape, colours=bulb: add(on, colours, shape * near)
    soft = smoothstep(80, 30, r)
    out = cast((1.5 * np.exp(-r * r / 11) + .34 * np.exp(-r / 6)) * soft)
    out += cast(.06 * np.exp(-r / 20) * soft, bulb * [1, .62, .34])
    # on each square, and a glint along its top edge
    ex, ey = (away(p, np.array([s[k] for s in squares]) + HALF) for k, p in ((0, px), (1, py)))
    face = smoothstep(2.6, 1.2, d)
    glint = face * smoothstep(-3.5, -7.5, ey)[:, :, None] * smoothstep(8.6, 5, abs(ex))[:, None]
    out += cast(np.maximum(dy / (r + 12), 0) / (1 + r * r / 420)) * np.einsum("nyx,nc->yxc", face, colour.astype(np.float32) + .01) * .62
    out += cast(np.exp(-abs(dx) / 9 - dy / 60) * (dy >= 0)) * glint.sum(0)[..., None] * .16
    for path in snow:
        cover = snow_cover(path, px, py)
        if cover.any():
            lit = cover * (.42 + .45 * (cover - snow_cover(path, px, py - 5)))   # brightest along its ridge
            out += cast(np.exp(-r / 9), bulb ** 2) * lit[..., None]
    return out


def film(recipe):
    """One loop of the light in a recipe, as (frames, rows, columns, 3) from 0 to 1, at half the plate's size."""
    rows, cols = -(-recipe["height"] // 4) * 2, W // 2
    px, py = np.arange(cols) * 2 + 1., np.arange(rows) * 2 + 1.   # pixel centres, in the plate's units
    t = np.arange(FRAMES)[:, None] / FRAMES
    out = np.zeros((FRAMES, rows, cols, 3), np.float32)
    year_of = lambda y: int((y - TOP) // YEAR)
    for year in sorted({year_of(y) for _, y, _, _ in recipe["squares"]}):
        top = TOP + HEAD + year * YEAR
        band = slice(*np.searchsorted(py, (top - 84, top + 215)))   # as far as a year's light reaches
        squares = [s for s in recipe["squares"] if year_of(s[1]) == year]
        ox, oy = (np.maximum(abs(away(p, np.array([s[k] for s in squares]) + HALF)) - 6.2, 0) for k, p in ((0, px), (1, py[band])))
        d = np.hypot(ox[:, None], oy[:, :, None])   # from every square to every pixel
        out[:, band] += square_light(squares, year, d, t, bool(recipe["bulbs"]), recipe["aurora"])
        bulbs = [(i, b) for i, b in enumerate(recipe["bulbs"]) if year_of(b[1]) == year]
        if bulbs:
            out[:, band] += bulb_light(bulbs, squares, recipe["snow"], year, d, px, py[band], t)
    out = 1 - np.exp(-1.25 * out)
    return np.where(out <= .0031308, 12.92 * out, 1.055 * np.maximum(out, 1e-5) ** (1 / 2.4) - .055)


def save(frames, path, crf=34):
    """Write frames (0 to 1) as a looping 10-bit AVIF."""
    with av.open(str(path), "w", format="avif", options={"loop": "0"}) as box:
        stream = box.add_stream("libsvtav1", rate=FPS, options={"preset": "3", "crf": str(crf), "svtav1-params": "tune=0"})
        stream.codec_context.height, stream.codec_context.width = frames.shape[1:3]
        stream.codec_context.pix_fmt = "yuv420p10le"
        for frame in frames:
            box.mux(stream.encode(av.VideoFrame.from_ndarray((frame * 65535 + .5).astype(np.uint16), format="rgb48le")))
        box.mux(stream.encode())


def recipes(data):
    """{file name: recipe} for every palette a plate drawn from this data could wear, whatever the weather does next."""
    out = {}
    today, last = dt.datetime.now(ZoneInfo("America/Toronto")).date().isoformat(), max(data["days"])
    for end in {min(today, last), last}:   # the data can already run past midnight in Toronto
        days = {d: n for d, n in data["days"].items() if d <= end}
        for look in (base + extra for base in themes.THEMES for extra in ("", "+cloudy", "+rain", "+night", "+drifts")):
            theme = themes.compose(look)
            recipe = light.recipe(render(days, data["total"], look, theme), theme["palette"], light.sky_for(look, {"day": False}))
            out[light.name(recipe)] = recipe
    return out


def main(folder):
    folder, saved = Path(folder), "assets/data.json"
    root = Path(__file__).resolve().parent.parent
    wanted = recipes(json.loads((root / saved).read_text()))
    # the live plate draws the last commit's data until this one lands, so leave it its light
    before = subprocess.run(["git", "show", f"HEAD:{saved}"], cwd=root, capture_output=True, text=True, check=True).stdout
    keep = {*wanted, *recipes(json.loads(before))}
    for old in folder.glob("*.avif"):
        if old.name not in keep:
            old.unlink()
    for name, recipe in wanted.items():
        if not (folder / name).exists():
            save(film(recipe), folder / name)
            print(f"{name} {(folder / name).stat().st_size // 1024} KB", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
