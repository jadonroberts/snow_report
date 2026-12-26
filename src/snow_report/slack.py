"""Compose the morning Slack post (Slack mrkdwn): a short overview that points to the conditions page."""

from __future__ import annotations

from datetime import datetime, timedelta

PAGES_URL = "https://jadonroberts.github.io/snow_report/"
EMOJI = {"Low": "🟢", "Moderate": "🟡", "Considerable": "🟠", "High": "🔴", "Extreme": "⚫"}
LEVEL = {"Low": 1, "Moderate": 2, "Considerable": 3, "High": 4, "Extreme": 5}


def _changes(d: dict) -> list[str]:
    """Things worth flagging: danger rising, a big storm, strong wind or severe cold within 48 h."""
    out: list[str] = []
    av = d.get("avalanche")
    if av and len(av["danger"]) > 1:
        today, tom = av["danger"][:2]
        if max(LEVEL.get(tom[k], 0) for k in ("alp", "tln", "btl")) > max(LEVEL.get(today[k], 0) for k in ("alp", "tln", "btl")):
            out.append("avalanche danger rises tomorrow")
    grid = d.get("nws_grid")
    if grid:
        start = datetime.fromisoformat(grid[0]["time"])
        two = [r for r in grid if datetime.fromisoformat(r["time"]) < start + timedelta(hours=48)]
        snow = sum(r["snow_in"] for r in two)
        if snow > 4:
            out.append(f"{snow:.0f}\" of snow in the next 48 h")
        gust = max(r["gust_mph"] for r in two)
        if gust > 50:
            out.append(f"gusts to {gust} mph")
        chill = min(r["wind_chill_f"] for r in two)
        if chill < -20:
            out.append(f"wind chills to {chill}°F")
    return out


def compose(d: dict) -> str:
    now = datetime.fromisoformat(d["fetched_iso"])
    lines = [f"*Cameron Pass conditions — {now:%a %b %-d}*"]

    av = d.get("avalanche")
    if av:
        t = av["danger"][0]
        probs = [p["problem"].lower() for p in av["problems"] if p["day"] == t["day"] and p["problem"] != "None listed"]
        trend = ""
        if len(av["danger"]) > 1:
            delta = LEVEL.get(av["danger"][1]["alp"], 0) - LEVEL.get(t["alp"], 0)
            trend = " · rising tomorrow" if delta > 0 else " · easing tomorrow" if delta < 0 else ""
        lines.append(f"{EMOJI.get(t['alp'], '⚪')} *{t['alp']}* avalanche danger above treeline"
                     + (f" ({', '.join(dict.fromkeys(probs))})" if probs else "") + trend)

    grid = d.get("nws_grid")
    if grid:
        snow7 = sum(r["snow_in"] for r in grid)
        chill = min(r["wind_chill_f"] for r in grid)
        lines.append(f"❄️ {snow7:.1f}\" new snow this week · coldest wind chill {chill}°F")

    road = d.get("road")
    if road:
        closures = [a["text"] for a in road.get("alerts") or [] if a["kind"] in ("roadClosures", "chainLaws")]
        lines.append(f"🚗 CO 14: {road['condition'].lower()}" + (f" — {closures[0]}" if closures else ""))

    for a in (d.get("alerts") or [])[:2]:
        lines.append(f"⚠️ *{a['event']}*")
    changes = _changes(d)
    if changes:
        lines.append(f"📈 Heads up: {'; '.join(changes)}")
    failed = list((d.get("errors") or {}).keys())
    if failed:
        lines.append(f"⚠️ Couldn't reach {', '.join(failed)} this morning.")

    lines.append("")
    lines.append(f"👉 *<{PAGES_URL}|Open today's full conditions dashboard>*")
    lines.append(f"_Automated summary. Always read the full <{d['links']['caic']}|CAIC forecast> before heading into avalanche terrain._")
    return "\n".join(lines)
