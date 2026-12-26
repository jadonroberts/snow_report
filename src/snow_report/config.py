"""Location and station settings for the Cameron Pass report."""

from __future__ import annotations

from dataclasses import dataclass
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Denver")

LAT = 40.52297
LON = -105.90094
NWS_OFFICE, NWS_X, NWS_Y = "BOU", 34, 99
NWS_OBS_STATIONS = ["K33V", "KGNB", "K20V", "KLAR", "KFNL"]

CAIC_BASE = "https://avalanche.state.co.us"
CAIC_PAGE = f"{CAIC_BASE}/?lat={LAT}&lng={LON}"
NWS_PAGE = f"https://forecast.weather.gov/MapClick.php?lat={LAT}&lon={LON}"
AFD_PAGE = f"https://forecast.weather.gov/product.php?site={NWS_OFFICE}&issuedby={NWS_OFFICE}&product=AFD"
AWDB = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1"


@dataclass(frozen=True)
class Snotel:
    id: str
    name: str
    elev_ft: int
    lat: float
    lon: float

    @property
    def triplet(self) -> str:
        return f"{self.id}:CO:SNTL"


SNOTEL = [
    Snotel("551", "Joe Wright", 10140, 40.53285, -105.88747),
    Snotel("1031", "Never Summer", 10300, 40.40392, -105.95567),
    Snotel("1123", "Long Draw Resv", 9980, 40.51154, -105.76540),
    Snotel("870", "Willow Park", 10710, 40.43397, -105.73588),
    Snotel("869", "Willow Creek Pass", 9520, 40.34734, -106.09520),
]
