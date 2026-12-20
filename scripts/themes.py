"""Looks for the contributions plate: holidays go by the calendar, everything else by the weather outside.

A look is a theme plus whatever the weather adds to it, like "winter+snow+drifts"; THEME=<look> forces one.
"""
import datetime as dt
import os

import weather

DEFAULT = {
    "palette": {
        "ground": "#0a110d", "line": "#1c2b22", "ink": "#ece6d6", "muted": "#8b9a8f", "faint": "#56665a",
        "empty": "#121c16", "now": "#ff9d4a",
        "ramp": ["#21492e", "#2b6b40", "#3a9149", "#76c25f", "#c6ec86"],
    },
    "sky": (),         # what hangs behind the numbers: clouds, stars
    "falling": (),     # weather layers drifting over the card
    "ledge": (),       # what lies along each year's top edge: snow, leaves, lights
    "settle": None,    # what lands on the napping gray cat: snow or a leaf
    "bulbs": (),       # light colours when the ledge has lights
    "scarf": None,     # one colour, or (base, stripe)
    "hat": None,
    "prop": None,      # what the tabby gets out once it sits down: umbrella or sunglasses
}

THEMES = {
    "default": DEFAULT,
    "winter": {
        "palette": {
            "ground": "#0b1320", "line": "#1d2b3f", "ink": "#eef3f8", "muted": "#94a6ba", "faint": "#5a6d83",
            "empty": "#131e2d", "now": "#ff9d4a",
            "ramp": ["#22436a", "#2c5f8e", "#3d7fb8", "#80b6e3", "#d9edff"],
        },
        "scarf": "#c9433c",
    },
    "cool": {
        "palette": {
            "ground": "#091214", "line": "#1a2c2f", "ink": "#e6efec", "muted": "#8aa2a1", "faint": "#536a6b",
            "empty": "#111d20", "now": "#ff9d4a",
            "ramp": ["#1c474c", "#24666b", "#2e8b89", "#66beb1", "#c0efdb"],
        },
        "scarf": "#3f6e57",
    },
    "hot": {
        "palette": {
            "ground": "#150d11", "line": "#34202a", "ink": "#fdf0e1", "muted": "#b59c95", "faint": "#77625f",
            "empty": "#211419", "now": "#7fe6e1",
            "ramp": ["#5a2140", "#97304a", "#d9553f", "#f79445", "#ffd980"],
        },
        "prop": "sunglasses",
    },
    "fall": {
        "palette": {
            "ground": "#0f1318", "line": "#232a33", "ink": "#efe8dc", "muted": "#9c9a94", "faint": "#61666d",
            "empty": "#161a1f", "now": "#a9d6ff",
            "ramp": ["#553d2d", "#74503a", "#996640", "#bd8749", "#dcb26e"],
        },
        "falling": ("leaves",),
        "ledge": ("leaves",),
        "settle": "leaf",
        "scarf": "#3f6e57",
    },
    "holidays": {
        "palette": {
            "ground": "#120d10", "line": "#2b1d22", "ink": "#f7f1ea", "muted": "#ab9ea2", "faint": "#6d5f64",
            "empty": "#1d1418", "now": "#ffd36b",
            "ramp": ["#5a1d25", "#86232d", "#b82a35", "#e2535a", "#ffc9c9"],
        },
        "falling": ("sparkles",),
        "ledge": ("lights",),
        "bulbs": ("#ff4a4a", "#fff4e0", "#ffd36b", "#fff4e0"),
        "scarf": ("#d8333a", "#f6f1ea"),
        "hat": "#d8333a",
    },
}

RAINY = {
    "ground": "#0c1116", "line": "#222b34", "ink": "#e7edf2", "muted": "#919da9", "faint": "#5b6672",
    "empty": "#141b22", "now": "#ffc24a",
    "ramp": ["#2a3a4a", "#3a5267", "#4f728b", "#83a8bf", "#cfe4ef"],
}

# what the weather adds on top of a theme
EXTRAS = {
    "night": {"sky": ("stars",)},
    "cloudy": {"sky": ("clouds",), "dull": .4},
    "rain": {"palette": RAINY, "falling": ("rain",), "prop": "umbrella"},
    "flurries": {"falling": ("flurries",)},
    "light-snow": {"falling": ("light snow",), "settle": "snow"},
    "snow": {"falling": ("snow",), "settle": "snow"},
    "heavy-snow": {"falling": ("snow",), "settle": "snow"},
    "drifts": {"ledge": ("snow",)},
}

# WMO weather code -> what it looks like out; 0 and 1 are clear
SKY = {**dict.fromkeys((2, 3, 45, 48), "cloudy"),
       **dict.fromkeys((51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99), "rain"),
       71: "light-snow", 73: "snow", 75: "heavy-snow", 77: "flurries", 85: "light-snow", 86: "heavy-snow"}

# (first day, last day, theme) as (month, day); windows may wrap past New Year.
HOLIDAYS = [((12, 20), (1, 3), "holidays")]
LEAF_SEASON = ((10, 1), (11, 30))   # the weather can't tell us when the trees turn


def _within(today, first, last):
    key = (today.month, today.day)
    return first <= key <= last if first <= last else key >= first or key <= last


def look_for(now, today):
    """Name the look for a weather reading."""
    holiday = next((t for a, b, t in HOLIDAYS if _within(today, a, b)), None)
    if holiday:
        parts = [holiday]
    elif now["temp"] < 5:
        parts = ["winter"]
    elif now["temp"] < 14:
        parts = ["fall" if _within(today, *LEAF_SEASON) else "cool"]
    elif now["temp"] < 27:
        parts = ["default"]
    else:
        parts = ["hot"]
    if now["code"] in SKY:
        parts.append(SKY[now["code"]])
    elif not now["day"]:
        parts.append("night")
    if now["snow"] >= 1:
        parts.append("drifts")
    return "+".join(parts)


def _dulled(colour, amount):
    """The same colour on a gray day."""
    rgb = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    gray = .3 * rgb[0] + .59 * rgb[1] + .11 * rgb[2]
    return "#" + "".join(f"{round(c + (gray - c) * amount):02x}" for c in rgb)


def compose(look):
    base, *extras = look.split("+")
    theme = {**DEFAULT, **THEMES[base]}
    for extra in extras:
        for key, value in EXTRAS[extra].items():
            if key in ("palette", "dull") and base in {t for _, _, t in HOLIDAYS}:
                continue   # holidays keep their colours whatever the weather
            if key == "dull":
                key, value = "palette", {**theme["palette"], "ramp": [_dulled(c, value) for c in theme["palette"]["ramp"]]}
            theme[key] = theme[key] + value if isinstance(value, tuple) else value
    return theme


def pick(today: dt.date, last=None):
    """The look for right now and the reading behind it; if the weather can't be reached, whatever the plate wore `last`."""
    look, now = os.environ.get("THEME"), None
    if not look:
        now = weather.now()
        look = look_for(now, today) if now else last or "default"
    return look, compose(look), now
