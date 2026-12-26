"""National Weather Service: gridded forecast, periods, alerts, discussion, observations."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from . import config as C
from .http import get_json

API = "https://api.weather.gov"


def _hours(duration: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?", duration)
    if not m:
        raise ValueError(f"bad duration {duration}")
    return int(m[1] or 0) * 24 + int(m[2] or 0)


def _expand(layer: dict, conv=lambda v, h: v) -> dict[datetime, float | None]:
    """Expand a grid layer's validTime intervals into hourly values (UTC keys)."""
    out: dict[datetime, float | None] = {}
    for item in layer.get("values", []):
        start_s, dur = item["validTime"].split("/")
        start = datetime.fromisoformat(start_s)
        hours = max(1, _hours(dur))
        val = item["value"]
        for i in range(hours):
            out[start + timedelta(hours=i)] = None if val is None else conv(val, hours)
    return out


def c_to_f(v: float) -> float:
    return v * 9 / 5 + 32


def grid_forecast(days: int = 7) -> list[dict]:
    props = get_json(f"{API}/gridpoints/{C.NWS_OFFICE}/{C.NWS_X},{C.NWS_Y}")["properties"]
    temp = _expand(props["temperature"], lambda v, h: c_to_f(v))
    chill = _expand(props.get("windChill", {}), lambda v, h: c_to_f(v))
    wind = _expand(props["windSpeed"], lambda v, h: v / 1.609)
    gust = _expand(props.get("windGust", {}), lambda v, h: v / 1.609)
    wdir = _expand(props.get("windDirection", {}))
    snow = _expand(props.get("snowfallAmount", {}), lambda v, h: v / 25.4 / h)  # in/hour
    sky = _expand(props.get("skyCover", {}))
    pop = _expand(props.get("probabilityOfPrecipitation", {}))

    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    end = now + timedelta(days=days)
    rows = []
    t = now
    while t < end:
        if t in temp:
            step = [t + timedelta(hours=i) for i in range(3)]
            tf = temp[t]
            rows.append(
                {
                    "time": t.astimezone(C.TZ).strftime("%Y-%m-%dT%H:00"),
                    "temp_f": round(tf),
                    "wind_chill_f": round(chill.get(t) if chill.get(t) is not None else tf),
                    "wind_mph": round(wind.get(t) or 0),
                    "gust_mph": round(gust.get(t) or wind.get(t) or 0),
                    "wind_dir_deg": wdir.get(t),
                    "snow_in": round(sum((snow.get(s) or 0) for s in step), 2),
                    "sky_pct": sky.get(t),
                    "precip_pct": pop.get(t) or 0,
                }
            )
        t += timedelta(hours=3)
    return rows


def periods() -> tuple[list[dict], str]:
    data = get_json(f"{API}/gridpoints/{C.NWS_OFFICE}/{C.NWS_X},{C.NWS_Y}/forecast")["properties"]
    rows = [
        {
            "period": p["name"],
            "temp_f": p["temperature"],
            "wind": f"{p['windSpeed']} {p['windDirection']}",
            "forecast": p["shortForecast"],
            "precip_pct": (p.get("probabilityOfPrecipitation") or {}).get("value") or 0,
            "detail": p["detailedForecast"],
        }
        for p in data["periods"]
    ]
    return rows, data.get("updateTime", "")


def alerts() -> list[dict]:
    data = get_json(f"{API}/alerts/active?point={C.LAT},{C.LON}", accept="application/geo+json")
    return [
        {"event": f["properties"]["event"], "headline": f["properties"].get("headline") or "", "ends": f["properties"].get("ends") or ""}
        for f in data.get("features", [])
    ]


def discussion_key_messages() -> dict:
    """Newest Area Forecast Discussion: its KEY MESSAGES section (public-domain NWS text)."""
    listing = get_json(f"{API}/products/types/AFD/locations/{C.NWS_OFFICE}")
    prod = get_json(listing["@graph"][0]["@id"])
    text = prod["productText"]
    m = re.search(r"\.KEY MESSAGES\.\.\.(.*?)(?:\n&&|\n\.DISCUSSION)", text, re.S)
    body = m[1] if m else ""
    bullets = [re.sub(r"\s+", " ", b).strip() for b in re.split(r"\n\s*-\s+", "\n" + body) if b.strip()]
    issued = datetime.fromisoformat(prod["issuanceTime"]).astimezone(C.TZ)
    return {"issued": issued.strftime("%a %b %-d, %-I:%M %p %Z"), "key_messages": bullets}


def observations() -> list[dict]:
    rows = []
    for sid in C.NWS_OBS_STATIONS:
        try:
            st = get_json(f"{API}/stations/{sid}")
            ob = get_json(f"{API}/stations/{sid}/observations/latest")["properties"]
        except RuntimeError:
            continue
        def val(k, f=lambda v: v):
            v = (ob.get(k) or {}).get("value")
            return None if v is None else round(f(v))
        rows.append(
            {
                "station": sid,
                "name": st["properties"]["name"],
                "elev_ft": round(st["properties"]["elevation"]["value"] * 3.281),
                "time": datetime.fromisoformat(ob["timestamp"]).astimezone(C.TZ).strftime("%Y-%m-%dT%H:%M"),
                "temp_f": val("temperature", c_to_f),
                "wind_mph": val("windSpeed", lambda v: v / 1.609),
                "gust_mph": val("windGust", lambda v: v / 1.609),
                "sky": ob.get("textDescription") or "",
            }
        )
    return rows
