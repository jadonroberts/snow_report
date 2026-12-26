from snow_report.slack import PAGES_URL, compose

BASE = {
    "fetched_iso": "2026-12-26T05:46-07:00",
    "links": {"caic": "https://avalanche.state.co.us/"},
    "errors": {},
    "alerts": [],
    "avalanche": {
        "danger": [
            {"day": "Saturday Dec 26", "alp": "Considerable", "tln": "Moderate", "btl": "Low"},
            {"day": "Sunday Dec 27", "alp": "High", "tln": "Considerable", "btl": "Moderate"},
        ],
        "problems": [{"day": "Saturday Dec 26", "problem": "Persistent slab"}],
    },
    "nws_grid": [
        {"time": "2026-12-26T05:00", "snow_in": 3.0, "gust_mph": 55, "wind_chill_f": -25},
        {"time": "2026-12-26T08:00", "snow_in": 2.0, "gust_mph": 30, "wind_chill_f": -5},
    ],
    "road": {"condition": "Snow with ice and snow packed", "alerts": [{"kind": "chainLaws", "text": "Traction law in effect"}]},
}


def test_post_is_short_and_links_the_dashboard():
    msg = compose(BASE)
    lines = msg.splitlines()
    assert lines[0] == "*Cameron Pass conditions — Sat Dec 26*"
    assert "🟠 *Considerable* avalanche danger above treeline (persistent slab) · rising tomorrow" in msg
    assert '❄️ 5.0" new snow this week · coldest wind chill -25°F' in msg
    assert "🚗 CO 14: snow with ice and snow packed — Traction law in effect" in msg
    assert "📈 Heads up: avalanche danger rises tomorrow; 5\" of snow in the next 48 h; gusts to 55 mph; wind chills to -25°F" in msg
    assert f"<{PAGES_URL}|Open today's full conditions dashboard>" in lines[-2]
    assert len(lines) <= 9


def test_failed_sources_are_named():
    msg = compose({**BASE, "avalanche": None, "errors": {"CAIC avalanche forecast": "timeout"}})
    assert "avalanche danger above treeline" not in msg
    assert "Couldn't reach CAIC avalanche forecast this morning." in msg
