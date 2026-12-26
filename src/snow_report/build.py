"""Fetch every source, write docs/data.json for the page and out/slack_message.txt for the post."""

from __future__ import annotations

import json
import sys
import traceback
from datetime import datetime
from pathlib import Path

from . import caic, nws, roads, snotel
from . import config as C
from .slack import compose

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
OUT = ROOT / "out"


def _try(name: str, fn, errors: dict):
    try:
        return fn()
    except Exception as exc:  # noqa: BLE001 - one failed source must not stop the rest
        errors[name] = str(exc)
        traceback.print_exc(file=sys.stderr)
        return None


def build() -> dict:
    errors: dict[str, str] = {}
    fetched = datetime.now(C.TZ)
    av = _try("CAIC avalanche forecast", caic.forecast, errors)
    grid = _try("NWS gridded forecast", nws.grid_forecast, errors)
    per = _try("NWS forecast periods", nws.periods, errors)
    alerts = _try("NWS alerts", nws.alerts, errors)
    afd = _try("NWS forecast discussion", nws.discussion_key_messages, errors)
    obs = _try("NWS observations", nws.observations, errors)
    sn = _try("SNOTEL", snotel.readings, errors)
    road = _try("CDOT road conditions", roads.conditions, errors)
    cams = _try("CDOT webcams", roads.cameras, errors)

    data = {
        "fetched": fetched.strftime("%a %b %-d, %-I:%M %p %Z"),
        "fetched_iso": fetched.isoformat(timespec="minutes"),
        "point": {"lat": C.LAT, "lon": C.LON},
        "links": {"caic": C.CAIC_PAGE, "nws": C.NWS_PAGE, "afd": C.AFD_PAGE},
        "errors": errors,
        "avalanche": av,
        "nws_grid": grid,
        "nws_periods": per[0] if per else None,
        "nws_updated": per[1] if per else None,
        "alerts": alerts,
        "afd": afd,
        "observations": obs,
        "snotel_now": sn[0] if sn else None,
        "snotel_week": sn[1] if sn else None,
        "road": road,
        "webcams": cams,
    }
    DOCS.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    (DOCS / "data.json").write_text(json.dumps(data, separators=(",", ":")))
    (OUT / "slack_message.txt").write_text(compose(data))
    return data


def main() -> int:
    data = build()
    for name, err in data["errors"].items():
        print(f"FAILED {name}: {err}", file=sys.stderr)
    print(f"Wrote {DOCS / 'data.json'} and {OUT / 'slack_message.txt'} ({len(data['errors'])} source(s) failed)")
    return 0
