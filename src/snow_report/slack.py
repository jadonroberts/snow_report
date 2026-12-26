"""Compose the morning Slack post (Slack mrkdwn) from the built data."""

from __future__ import annotations

from datetime import datetime, timedelta

PAGES_URL = "https://jadonroberts.github.io/snow_report/"
EMOJI = {"Low": "🟢", "Moderate": "🟡", "Considerable": "🟠", "High": "🔴", "Extreme": "⚫"}
LEVEL = {"Low": 1, "Moderate": 2, "Considerable": 3, "High": 4, "Extreme": 5}


def _band(v: str) -> str:
    return f"{EMOJI.get(v, '⚪')} {v}"


def compose(d: dict) -> str:
    lines: list[str] = []
    now = datetime.fromisoformat(d["fetched_iso"])
    lines.append(f"*Cameron Pass morning report — {now:%a %b %-d}*")
    changing: list[str] = []

    av = d.get("avalanche")
    if av:
        today = av["danger"][0]
        lines.append(f"*Avalanche danger today:* Alpine {_band(today['alp'])} · Treeline {_band(today['tln'])} · Below {_band(today['btl'])}")
        if len(av["danger"]) > 1:
            tom = av["danger"][1]
            lines.append(f"_Tomorrow:_ {EMOJI.get(tom['alp'], '')} {tom['alp']} / {EMOJI.get(tom['tln'], '')} {tom['tln']} / {EMOJI.get(tom['btl'], '')} {tom['btl']}")
            if max(LEVEL.get(tom[k], 0) for k in ("alp", "tln", "btl")) > max(LEVEL.get(today[k], 0) for k in ("alp", "tln", "btl")):
                changing.append("danger rises tomorrow")
        for p in [p for p in av["problems"] if p["day"] == today["day"]]:
            if p["problem"] == "None listed":
                lines.append("*Problem:* none listed")
                continue
            asp = " / ".join(x for x in (f"alpine {p['aspects_alp']}" if p["aspects_alp"] else "", f"treeline {p['aspects_tln']}" if p["aspects_tln"] else "", f"below {p['aspects_btl']}" if p["aspects_btl"] else "") if x)
            lines.append(f"*Problem:* {p['problem']}, {p['likelihood'].lower()}, {p['size']}" + (f" — {asp}" if asp else ""))
    grid = d.get("nws_grid")
    if grid:
        start = datetime.fromisoformat(grid[0]["time"])
        day = [r for r in grid if datetime.fromisoformat(r["time"]) < start + timedelta(hours=24)]
        two = [r for r in grid if datetime.fromisoformat(r["time"]) < start + timedelta(hours=48)]
        hi, lo = max(r["temp_f"] for r in day), min(r["temp_f"] for r in day)
        wc = min(r["wind_chill_f"] for r in day)
        wind = max(r["wind_mph"] for r in day)
        gust = max(r["gust_mph"] for r in day)
        snow24 = sum(r["snow_in"] for r in day)
        snow7 = sum(r["snow_in"] for r in grid)
        wc7 = min(r["wind_chill_f"] for r in grid)
        lines.append(f"*Next 24 h:* {hi}° / {lo}°F, wind chill to {wc}°F, wind to {wind} mph, gusts {gust} mph, {snow24:.1f}\" new snow")
        lines.append(f"*7 days:* {snow7:.1f}\" new snow, coldest wind chill {wc7}°F")
        if sum(r["snow_in"] for r in two) > 4:
            changing.append(f"{sum(r['snow_in'] for r in two):.0f}\" of snow due in 48 h")
        if max(r["gust_mph"] for r in two) > 50:
            changing.append(f"gusts to {max(r['gust_mph'] for r in two)} mph")
        if min(r["wind_chill_f"] for r in two) < -20:
            changing.append(f"wind chills to {min(r['wind_chill_f'] for r in two)}°F")
    road = d.get("road")
    if road:
        extra = "; ".join(a["text"] for a in road.get("alerts") or [] if a["kind"] in ("roadClosures", "chainLaws"))
        lines.append(f"*CO 14 over Cameron Pass:* {road['condition']}" + (f" — {extra}" if extra else ""))
    for a in d.get("alerts") or []:
        lines.append(f"⚠️ *{a['event']}* — {a['headline']}")
    sn = {r["station"]: r for r in d.get("snotel_now") or []}
    parts = []
    for name in ("Joe Wright", "Never Summer"):
        r = sn.get(name)
        if r and r["depth_in"] is not None:
            ch = r.get("depth_change_24h")
            parts.append(f"{name} {r['depth_in']:g}\"" + (f" ({ch:+g}\" 24 h)" if ch is not None else ""))
    if parts:
        jw = sn.get("Joe Wright")
        pct = f", Joe Wright SWE {jw['swe_pct_median']}% of median" if jw and jw.get("swe_pct_median") is not None else ""
        lines.append(f"*SNOTEL:* {', '.join(parts)}{pct}")
    if changing:
        lines.append(f"*What's changing:* {'; '.join(changing)}")
    for name in d.get("errors") or {}:
        lines.append(f"⚠️ Couldn't reach {name} this morning; check it directly before going out.")
    lines.append(f"<{d['links']['caic']}|CAIC forecast> · <{PAGES_URL}|Conditions page>")
    lines.append("_Automated summary. Always read the full CAIC forecast before travelling in avalanche terrain._")
    return "\n".join(lines)
