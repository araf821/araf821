"""Lays filmed light into a finished plate.

GitHub shows images without scripts, so shaders can't run there; they are filmed ahead of time as short loops instead.
The skies never change and live in skies/. The light on the squares follows the data, so the scheduled refresh films it
(bake.py) and names each loop after exactly what it lights. The sky can play even when the matching glow is unavailable.
"""
import base64
import hashlib
import json
import random
import re

from contributions import TOP, W, YEAR
from themes import HOLIDAYS

METHOD = 1   # raise this when bake.py would film the same squares differently

SNOW_SKY_HEIGHT = 360
SNOW_SKIES = {"flurries": "snow-light.avif", "light-snow": "snow-light.avif",
              "snow": "snow-steady.avif", "heavy-snow": "snow-heavy.avif"}

SQUARE = re.compile(r'<rect x="([\d.]+)" y="([\d.]+)" width="[\d.]+" height="[\d.]+" rx="4" fill="(#\w+)"/>')
BULB = re.compile(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="9.5" fill="(#\w+)"')
SNOWBANK = re.compile(r'd="([^"]+)" fill="#e9f3fd"')
LANDED = re.compile(r'class="dot" style="animation-delay:([\d.]+)s"><rect x="[\d.]+" y="([\d.]+)"')

# how strongly a square glows: empty, the five shades of the ramp, today
GLOW = (0, .10, .22, .5, 1, 1.7, 3.2)
GLOW_HOLIDAYS = (0, .10, .22, .5, 1, 1.35, 3.6)
# light is more saturated than the thing it comes from
LAMP = {"#ff4a4a": "#ff2a22", "#fff4e0": "#ffdfae", "#ffd36b": "#ffb62e"}
TODAY_HOLIDAYS = "#ff9a1f"


def height(svg):
    return int(re.search(r'viewBox="0 0 \d+ (\d+)"', svg)[1])


def sky_for(look, now):
    """The filmed sky behind a look, if it has one."""
    base, *extras = look.split("+")
    if now and base in {theme for _, _, theme in HOLIDAYS}:
        return "hills-clear.avif" if "night" in extras else "hills.avif"
    if base == "winter":
        for extra in extras:
            if extra in SNOW_SKIES:
                return SNOW_SKIES[extra]
        if now and not now["day"]:
            return "aurora.avif" if "night" in extras else "clouds.avif" if "cloudy" in extras else None
    return None


def recipe(svg, palette, sky):
    """Everything the light on a plate depends on, read straight off the drawing so the two can't disagree."""
    bulbs = [(float(x), float(y), LAMP.get(c, c)) for x, y, c in BULB.findall(svg)]
    fills = [palette["empty"], *palette["ramp"], palette["now"]]
    squares = dict(zip(fills, zip(fills, GLOW_HOLIDAYS if bulbs else GLOW)))
    if bulbs:
        squares[palette["now"]] = (TODAY_HOLIDAYS, GLOW_HOLIDAYS[-1])
    return {"method": METHOD, "height": height(svg),
            "squares": [(float(x), float(y), *squares[c]) for x, y, c in SQUARE.findall(svg)],
            "bulbs": bulbs, "snow": SNOWBANK.findall(svg) if bulbs else [],
            "aurora": sky == "aurora.avif"}   # its green spills onto the squares


def name(recipe):
    """The file a recipe's loop is kept in: anything that would change the picture changes the name."""
    return hashlib.sha256(json.dumps(recipe).encode()).hexdigest()[:16] + ".avif"


def image(loop, high, mask):
    return (f'<image href="data:image/avif;base64,{base64.b64encode(loop).decode()}" width="{W}" height="{high}" '
            f'preserveAspectRatio="none" mask="url(#{mask})"/>')


def flakes(n=95):
    """Small far-off snow falling behind the numbers."""
    rnd, out = random.Random(25), []
    for _ in range(n):
        x, near = rnd.uniform(0, W), rnd.random()
        dur = 26 - 13 * near + rnd.uniform(-2, 2)
        out.append(f'<g class="far" style="animation-duration:{dur:.1f}s;animation-delay:-{rnd.uniform(0, dur):.1f}s">'
                   f'<circle class="sway" style="animation-duration:{rnd.uniform(2.4, 4.6):.1f}s;animation-delay:-{rnd.uniform(0, 4):.1f}s" '
                   f'cx="{x:.0f}" r="{.7 + 1.1 * near:.1f}" fill="#aab4d8" opacity="{.35 + .4 * near:.2f}"/></g>')
    return "".join(out)


def backdrop(svg, palette, sky, loop):
    """What goes behind everything: the ground again, since light only blends with what's in its own group, and the sky."""
    h = height(svg)
    ground = f'<rect width="{W}" height="{h}" fill="{palette["ground"]}"/>'
    if not sky:
        return (f'<g class="baked">{ground}<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="19.5" fill="none" '
                f'stroke="{palette["line"]}"/></g>')
    hills = sky.startswith("hills")
    high, fade = (320, .74) if hills else (1188, .9)
    if sky.startswith("snow-"):
        high, fade = SNOW_SKY_HEIGHT, .62
    snowing = f'<g mask="url(#sky)">{flakes()}</g>' if hills and 'class="flake"' in svg else ""
    return (f'<linearGradient id="dim" x2="0" y2="1"><stop offset="{fade}" stop-color="#fff"/><stop offset="1"/></linearGradient>'
            f'<mask id="sky"><rect width="{W}" height="{high}" fill="url(#dim)"/></mask>'
            f'<g class="baked">{ground}{image(loop, high, "sky")}{snowing}</g>')


def glow(svg, loop):
    """The light over the squares, each year coming on just after the tabby has run through it."""
    h, landed = height(svg), {}
    for delay, y in LANDED.findall(svg):
        year = int((float(y) - TOP) // YEAR)
        landed[year] = max(landed.get(year, 0), float(delay))
    edges = [TOP - 20 + i * YEAR for i in range(len(landed))] + [h + 4]
    grads, bands = [], []
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        a, b = a - 40, b + 40
        soft = 40 / (b - a)
        grads.append(f'<linearGradient id="on{i}" gradientUnits="userSpaceOnUse" x2="0" y1="{a:.0f}" y2="{b:.0f}">'
                     f'<stop stop-color="#fff" stop-opacity="0"/><stop offset="{soft:.3f}" stop-color="#fff"/>'
                     f'<stop offset="{1 - soft:.3f}" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
        bands.append(f'<rect class="lit" style="animation-delay:{landed[i] + .5:.2f}s" y="{a:.0f}" width="{W}" height="{b - a:.0f}" fill="url(#on{i})"/>')
    return (f'{"".join(grads)}<mask id="glow" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{h}">{"".join(bands)}</mask>'
            f'<g class="baked" style="mix-blend-mode:screen">{image(loop, -(-h // 4) * 4, "glow")}</g>')


def dress(svg, palette, sky, sky_loop, loop):
    """The plate with its light on. Anyone who asked for less motion still gets the plate as it was drawn."""
    stage, tabby = '<g clip-path="url(#card)">', '<g class="tab">'
    swaps = ""   # what was drawn to stand in for light makes way for the real thing
    if sky:
        swaps += f".cloud,.star{'' if sky == 'hills-clear.avif' else ',.moon'}{{display:none}}"
    if loop and BULB.search(svg):   # bulbs turn to unlit glass, and the snow dims so they can colour it
        swaps += '.bulb{animation:none;opacity:.6}.bulb circle{display:none}.fade[fill="#e9f3fd"]{fill:#5f6580;opacity:1}'
    css = (".lit{animation:lit 1.4s ease-out both}@keyframes lit{from{opacity:0}}"
           ".far{animation:far linear infinite}@keyframes far{from{transform:translateY(-6px)}to{transform:translateY(326px)}}"
           f"@media (prefers-reduced-motion:reduce){{.baked{{display:none}}}}@media (prefers-reduced-motion:no-preference){{{swaps}}}")
    head, body = svg.split(stage, 1)
    behind, front = body.split(tabby, 1)
    return (head.replace("</style>", f"\n{css}</style>", 1) + stage + backdrop(svg, palette, sky, sky_loop)
            + behind + (glow(svg, loop) if loop else "") + tabby + front)
