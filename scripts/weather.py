"""What it's like outside right now, from Open-Meteo (free, no key)."""
import json
import urllib.request

# the action runs on GitHub's machines, so the city is fixed: Toronto
URL = ("https://api.open-meteo.com/v1/forecast?latitude=43.65&longitude=-79.38"
       "&current=temperature_2m,weather_code,snow_depth")


def now(tries=3):
    """{"temp": °C, "code": WMO weather code, "snow": cm lying}, or None if the service can't be reached."""
    for _ in range(tries):
        try:
            with urllib.request.urlopen(URL, timeout=10) as r:
                c = json.load(r)["current"]
            return {"temp": float(c["temperature_2m"]), "code": int(c["weather_code"]),
                    "snow": float(c["snow_depth"] or 0) * 100}
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"weather lookup failed: {e}")
    return None
