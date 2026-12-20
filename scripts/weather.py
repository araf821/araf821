"""Toronto weather from Open-Meteo, with observed snowfall from Billy Bishop Airport."""
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from threading import Lock

# the action runs on GitHub's machines, so the city is fixed: Toronto
URL = ("https://api.open-meteo.com/v1/forecast?latitude=43.65&longitude=-79.38"
       "&current=temperature_2m,weather_code,snow_depth,is_day")
METAR = urllib.request.Request(
    "https://aviationweather.gov/api/data/metar?ids=CYTZ&format=json",
    headers={"User-Agent": "araf821-profile/1.0 (https://github.com/araf821/araf821)"},
)
SNOW_CODES = {71, 73, 75, 77, 85, 86}
SNOW_GROUP = re.compile(r"([+-]?)(?:SH|TS)?(?:RA|DZ|PL|UP)?(SN|SG)(?:RA|DZ|PL|UP)?")
OBSERVATION_LOCK = Lock()
next_observation_at = 0.0
observed_snow = None


def now(tries=3, timeout=10):
    """Return the current reading, including snowfall the model may have missed."""
    with ThreadPoolExecutor(max_workers=1) as pool:
        observed = pool.submit(_observed_snow_code, min(timeout, 1.5))
        reading = _model_now(tries, timeout)
        code = observed.result()
    if reading and code is not None and reading["code"] not in SNOW_CODES:
        reading["code"] = code
    return reading


def _model_now(tries, timeout):
    for _ in range(tries):
        try:
            with urllib.request.urlopen(URL, timeout=timeout) as r:
                c = json.load(r)["current"]
            return {"temp": float(c["temperature_2m"]), "code": int(c["weather_code"]),
                    "snow": float(c["snow_depth"] or 0) * 100, "day": bool(c["is_day"])}
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"weather lookup failed: {e}")
    return None


def _observed_snow_code(timeout):
    """Share one station lookup per minute across requests in this process."""
    global next_observation_at, observed_snow
    with OBSERVATION_LOCK:
        if time.monotonic() >= next_observation_at:
            observed_snow = _fetch_snow_code(timeout)
            next_observation_at = time.monotonic() + 60
        return observed_snow


def _fetch_snow_code(timeout):
    try:
        with urllib.request.urlopen(METAR, timeout=timeout) as response:
            [report] = json.load(response)
        if not 0 <= time.time() - report["obsTime"] <= 30 * 60:
            return None
        weather = report.get("wxString")
        if isinstance(weather, str):
            for group in weather.split():
                snow = SNOW_GROUP.fullmatch(group)
                if snow:
                    return 77 if snow[2] == "SG" else {"-": 71, "": 73, "+": 75}[snow[1]]
    except (OSError, HTTPException, KeyError, TypeError, ValueError) as e:
        print(f"Billy Bishop weather lookup failed: {e}")
    return None
