import json
from pathlib import Path

import pytest

from snow_report import roads

FIX = json.loads((Path(__file__).parent / "fixtures" / "cdot.json").read_text())


@pytest.fixture(autouse=True)
def fake_feed(monkeypatch):
    def get_json(url, **_):
        if "/cameras/" in url:
            return FIX["cameras"]
        cls = url.split("eventClassifications=")[1].split("&")[0]
        return FIX.get(cls, {"features": []})

    monkeypatch.setattr(roads, "get_json", get_json)


def test_segment_conditions():
    r = roads.conditions()
    assert r["segment"] == "CO 14: County Road 30 to County Road 69 from Mile Point 51"
    assert r["segment_name"] == "Cameron Pass"
    assert r["condition"] == "Snow with ice and snow packed"
    assert r["mile_points"] == [51.3, 88.9]
    assert r["weather"] == "Mostly clear. Wind gusts of up to 32 mph are expected."
    assert r["updated"] == "2026-12-26T07:27"


def test_only_alerts_on_the_segment():
    kinds = [a["kind"] for a in roads.conditions()["alerts"]]
    assert kinds == ["chainLaws"]  # the height limit at MP 107 is outside MP 51-89


def test_cameras_east_then_west():
    cams = roads.cameras()
    assert [c["view"] for c in cams] == ["Looking East", "Looking West"]
    assert cams[0]["url"].endswith("CAM2POR-E.jpg")
    assert cams[0]["image_time"] == "2026-12-23T18:41"
