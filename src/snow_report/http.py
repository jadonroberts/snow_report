"""Small HTTP helper with retries (standard library only)."""

from __future__ import annotations

import json
import time
import urllib.request
from typing import Any

USER_AGENT = "snow-report (github.com/jadonroberts/snow_report)"


def get_json(url: str, *, timeout: float = 60, retries: int = 1, accept: str = "application/json") -> Any:
    """GET a URL and parse JSON, retrying once on any error."""
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except Exception as exc:  # noqa: BLE001 - surface any failure after retrying
            last = exc
            if attempt < retries:
                time.sleep(3)
    raise RuntimeError(f"GET {url} failed: {last}") from last
