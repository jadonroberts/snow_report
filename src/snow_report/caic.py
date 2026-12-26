"""Colorado Avalanche Information Center forecast for the point."""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone

from . import config as C
from .http import get_json

ASPECTS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
PROBLEM_NAMES = {
    "persistentSlab": "Persistent slab",
    "deepPersistentSlab": "Deep persistent slab",
    "windSlab": "Wind slab",
    "stormSlab": "Storm slab",
    "wetSlab": "Wet slab",
    "wetLoose": "Wet loose",
    "dryLoose": "Dry loose",
    "cornice": "Cornice",
    "glide": "Glide",
}


def _in_ring(x: float, y: float, ring: list) -> bool:
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][:2]
        xj, yj = ring[j][:2]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _contains(geom: dict, x: float, y: float) -> bool:
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return any(_in_ring(x, y, p[0]) for p in polys)


def strip_html(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _product(product_type: str) -> tuple[dict, dict]:
    base = f"{C.CAIC_BASE}/avid/products/all"
    products = get_json(f"{base}?productType={product_type}&includeExpired=true")
    areas = get_json(f"{base}/area?productType={product_type}&includeExpired=true")
    ids = {f["id"] for f in areas["features"] if _contains(f["geometry"], C.LON, C.LAT)}
    now = datetime.now(timezone.utc)
    cands = [p for p in products if p.get("areaId") in ids]
    if not cands:
        raise RuntimeError(f"no CAIC {product_type} covers the point")

    def covers(p):
        return datetime.fromisoformat(p["issueDateTime"].replace("Z", "+00:00")) <= now <= datetime.fromisoformat(
            p["expiryDateTime"].replace("Z", "+00:00")
        )

    prod = next((p for p in cands if covers(p)), max(cands, key=lambda p: p["issueDateTime"]))
    area = next(f for f in areas["features"] if f["id"] == prod["areaId"])
    return prod, area


def _day_label(iso: str) -> str:
    # Each rating's date is its expiry (16:30 local); the forecast day is that same date.
    d = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(C.TZ)
    return d.strftime("%A %b %-d")


def forecast() -> dict:
    prod, area = _product("avalancheforecast")
    danger = []
    for day in prod["dangerRatings"]["days"][:2]:
        exp = datetime.fromisoformat(day["date"].replace("Z", "+00:00")).astimezone(C.TZ)
        danger.append(
            {
                "day": _day_label(day["date"]),
                "valid_until": exp.strftime("%Y-%m-%d %H:%M %Z"),
                "alp": day["alp"].capitalize(),
                "tln": day["tln"].capitalize(),
                "btl": day["btl"].capitalize(),
            }
        )
    problems = []
    for i, day_probs in enumerate(prod["avalancheProblems"]["days"][:2]):
        label = danger[i]["day"] if i < len(danger) else ""
        for p in day_probs:
            ae = p.get("aspectElevations", [])
            def asp(band):
                return " ".join(a for a in ASPECTS if f"{a.lower()}_{band}" in ae)
            size = p.get("expectedSize") or {}
            lo, hi = size.get("min"), size.get("max")
            problems.append(
                {
                    "day": label,
                    "problem": PROBLEM_NAMES.get(p["type"], p["type"]),
                    "likelihood": (p.get("likelihood") or "").replace("_", " ").capitalize(),
                    "size": f"D{float(lo):g}–D{float(hi):g}" if lo and hi else "",
                    "aspects_alp": asp("alp"),
                    "aspects_tln": asp("tln"),
                    "aspects_btl": asp("btl"),
                }
            )
    if not problems:
        problems.append({"day": danger[0]["day"] if danger else "", "problem": "None listed", "likelihood": "", "size": "",
                         "aspects_alp": "", "aspects_tln": "", "aspects_btl": ""})
    summary = ""
    days = (prod.get("avalancheSummary") or {}).get("days") or []
    if days:
        summary = strip_html(days[0].get("content", ""))
    issued = datetime.fromisoformat(prod["issueDateTime"].replace("Z", "+00:00")).astimezone(C.TZ)
    return {
        "issued": issued.strftime("%a %b %-d, %-I:%M %p %Z"),
        "danger": danger,
        "problems": problems,
        "summary": summary,
        "zone": area["geometry"],
    }
