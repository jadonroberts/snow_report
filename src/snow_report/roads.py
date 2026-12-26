"""CDOT road conditions and webcams for CO 14 over Cameron Pass (the feed behind COtrip)."""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone

from . import config as C
from .http import get_json

API = "https://api-511x-co.carsprogram.org"
ROUTE = "CO 14"
SEGMENT_FROM_TO = "County Road 30 to County Road 69"
SEGMENT_MP = (51.3, 88.9)
CAMERA_NAME = "CO-14 MP 063.00 EB : 1.2 mi W of Cameron Pass"
COTRIP_PAGE = "https://www.cotrip.org/road-conditions"
EVENT_CLASSES = ["roadClosures", "chainLaws", "restrictions", "roadReports", "roadWork&maxBeginDateOffset=7200000"]


def _text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _local(ms: int | None) -> str | None:
    if not ms:
        return None
    return datetime.fromtimestamp(ms / 1000, timezone.utc).astimezone(C.TZ).strftime("%Y-%m-%dT%H:%M")


def _mp_range(props: dict) -> tuple[float, float] | None:
    loc = (props.get("eventReport") or {}).get("location") or {}
    a = (loc.get("primaryPoint") or {}).get("linearReference")
    b = (loc.get("secondaryPoint") or {}).get("linearReference", a)
    if a is None:
        return None
    return (min(a, b), max(a, b))


def _overlaps(r: tuple[float, float] | None) -> bool:
    return r is None or (r[0] <= SEGMENT_MP[1] and r[1] >= SEGMENT_MP[0])


def conditions() -> dict:
    feats = get_json(f"{API}/events/map-features?eventClassifications=winterDriving")["features"]
    seg = next(
        (f["properties"] for f in feats
         if f["properties"].get("route") == ROUTE and (f["properties"].get("eventReport", {}).get("fromTo") or "").startswith(SEGMENT_FROM_TO)),
        None,
    )
    if seg is None:  # fall back to whichever CO 14 segment covers MP 63
        seg = next(
            (f["properties"] for f in feats
             if f["properties"].get("route") == ROUTE and (r := _mp_range(f["properties"])) and r[0] <= 63 <= r[1]),
            None,
        )
    if seg is None:
        raise RuntimeError("CO 14 Cameron Pass segment not found in the CDOT feed")
    rep = seg.get("eventReport") or {}
    desc = rep.get("eventDescription") or {}
    full = desc.get("descriptionFull") or seg.get("description") or ""
    m = re.search(r"data-test-desc-ndfd>(.*?)</p>", full, re.S)
    mp = _mp_range(seg)

    alerts = []
    for cls in EVENT_CLASSES:
        try:
            for f in get_json(f"{API}/events/map-features?eventClassifications={cls}")["features"]:
                p = f["properties"]
                if p.get("route") == ROUTE and _overlaps(_mp_range(p)):
                    alerts.append({"kind": cls.split("&")[0], "text": _text(p.get("tooltip") or p.get("title") or "")})
        except RuntimeError:
            continue

    return {
        "segment": f"{ROUTE}: " + (rep.get("fromTo") or SEGMENT_FROM_TO),
        "segment_name": (re.search(r"data-test-desc-segments='([^']*)'", full) or [None, ""])[1],
        "mile_points": [round(mp[0], 1), round(mp[1], 1)] if mp else None,
        "condition": desc.get("tellMeText") or _text(seg.get("title") or ""),
        "summary": _text(re.sub(r"<p data-test-desc-ndfd>.*?</p>", "", full, flags=re.S)),
        "weather": _text(m[1]) if m else "",
        "updated": _local(seg.get("updated")),
        "alerts": alerts,
        "link": COTRIP_PAGE,
    }


def cameras() -> list[dict]:
    feats = get_json(f"{API}/cameras/map-features")["features"]
    views = []
    for f in feats:
        p = f["properties"]
        if p.get("name") == CAMERA_NAME:
            for v in p.get("views", []):
                if v.get("url"):
                    views.append({"camera": p["name"], "view": v.get("name", ""), "url": v["url"],
                                  "image_time": _local(v.get("imageTimestamp")), "broken": bool(v.get("broken"))})
    if not views:
        raise RuntimeError(f"camera '{CAMERA_NAME}' not found in the CDOT feed")
    order = {"Looking East": 0, "Looking West": 1}
    views.sort(key=lambda v: order.get(v["view"], 9))
    return views
