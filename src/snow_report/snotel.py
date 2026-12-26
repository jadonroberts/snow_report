"""NRCS SNOTEL snowpack readings near the pass."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from . import config as C
from .http import get_json

STATION_UTC_OFFSET = timedelta(hours=-8)  # AWDB reports SNOTEL times in standard Pacific time


def readings(days: int = 7) -> tuple[list[dict], list[dict]]:
    today = datetime.now(C.TZ).date()
    begin = (today - timedelta(days=days)).isoformat()
    end = (today + timedelta(days=1)).isoformat()
    trips = ",".join(s.triplet for s in C.SNOTEL)
    hourly = get_json(
        f"{C.AWDB}/data?stationTriplets={trips}&elements=SNWD,WTEQ,TOBS&duration=HOURLY"
        f"&beginDate={begin}%2000:00&endDate={end}%2000:00",
        timeout=90,
    )
    daily = get_json(
        f"{C.AWDB}/data?stationTriplets={trips}&elements=WTEQ&duration=DAILY"
        f"&beginDate={(today - timedelta(days=2)).isoformat()}&endDate={today.isoformat()}&centralTendencyType=MEDIAN",
        timeout=90,
    )
    medians: dict[str, float | None] = {}
    for st in daily:
        for el in st["data"]:
            vals = [v for v in el["values"] if v.get("median") is not None]
            medians[st["stationTriplet"]] = vals[-1]["median"] if vals else None

    by_trip = {s.triplet: s for s in C.SNOTEL}
    now_rows, week_rows = [], []
    for st in hourly:
        meta = by_trip[st["stationTriplet"]]
        series: dict[datetime, dict] = {}
        for el in st["data"]:
            code = el["stationElement"]["elementCode"]
            for v in el["values"]:
                naive = datetime.strptime(v["date"][:16], "%Y-%m-%d %H:%M")
                t = (naive - STATION_UTC_OFFSET).replace(tzinfo=timezone.utc).astimezone(C.TZ)
                series.setdefault(t, {})[code] = v.get("value")
        times = sorted(series)
        if not times:
            continue

        def latest(code):
            for t in reversed(times):
                if series[t].get(code) is not None:
                    return t, series[t][code]
            return None, None

        def at_or_before(code, target):
            best = None
            for t in times:
                if t <= target and series[t].get(code) is not None:
                    best = series[t][code]
            return best

        t_last, depth = latest("SNWD")
        _, swe = latest("WTEQ")
        _, temp = latest("TOBS")
        ref = t_last or times[-1]
        d24 = at_or_before("SNWD", ref - timedelta(hours=24))
        d7 = at_or_before("SNWD", ref - timedelta(days=7)) or next((series[t]["SNWD"] for t in times if series[t].get("SNWD") is not None), None)
        med = medians.get(meta.triplet)
        now_rows.append(
            {
                "station": meta.name,
                "id": meta.id,
                "elev_ft": meta.elev_ft,
                "lat": meta.lat,
                "lon": meta.lon,
                "depth_in": depth,
                "depth_change_24h": None if depth is None or d24 is None else depth - d24,
                "depth_change_7d": None if depth is None or d7 is None else depth - d7,
                "swe_in": swe,
                "swe_median_in": med,
                "swe_pct_median": round(100 * swe / med) if swe is not None and med else None,
                "temp_f": temp,
                "obs_time": ref.strftime("%Y-%m-%dT%H:%M"),
            }
        )
        for t in times:
            if t.hour % 6 == 0:
                row = series[t]
                week_rows.append(
                    {"station": meta.name, "time": t.strftime("%Y-%m-%dT%H:00"),
                     "depth_in": row.get("SNWD"), "swe_in": row.get("WTEQ"), "temp_f": row.get("TOBS")}
                )
    order = [s.name for s in C.SNOTEL]
    now_rows.sort(key=lambda r: order.index(r["station"]))
    return now_rows, week_rows
