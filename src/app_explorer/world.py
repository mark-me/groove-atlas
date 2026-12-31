"""The countries of the world, and where a place is on the map of them."""

import json
import math
import re
from functools import cache
from pathlib import Path

# The width of the map, in its own units
WIDTH = 2000
# How far down the equator is, which leaves the north in the frame
EQUATOR = 640
# What Discogs calls a country, when that is not the name on the map. A country that is gone is not in
# it: "Yugoslavia" is not one country of now
DISCOGS = {
    "UK": "GB", "US": "US", "USA": "US", "Czech Republic": "CZ", "Hong Kong": "HK", "Macedonia": "MK", "South Korea": "KR",
    "North Korea": "KP", "Russia": "RU", "Taiwan": "TW", "Turkey": "TR", "Ivory Coast": "CI", "Vietnam": "VN", "Iran": "IR",
    "German Democratic Republic (GDR)": "DE", "Trinidad & Tobago": "TT", "Bosnia & Herzegovina": "BA", "Venezuela": "VE",
    "Bolivia": "BO", "Moldova, Republic of": "MD", "Tanzania": "TZ", "Syria": "SY", "Swaziland": "SZ", "Laos": "LA", "Macau": "MO",
    "Türkiye": "TR", "UAE": "AE", "Antigua & Barbuda": "AG", "Cape Verde": "CV",
}


@cache
def countries() -> dict:
    """The countries by their code of two letters, as docs-site/world_outline.py made them.

    Returns:
        dict: Per country its `name`, and `at`, the middle of its largest part, for one that is large
            enough to be on the map.
    """
    found = json.loads((Path(__file__).parent / "static" / "world.json").read_text())
    return {code: {"name": one["name"], "at": one.get("at")} for code, one in found.items()}


def project(longitude: float, latitude: float) -> tuple[float, float]:
    """Where a place is on the map.

    By Miller: a country keeps its shape, and the north is not as large as Mercator makes it.

    Args:
        longitude (float): Its degrees to the east.
        latitude (float): Its degrees to the north.
    """
    unit = WIDTH / (2 * math.pi)
    down = 1.25 * math.log(math.tan(math.pi / 4 + 0.4 * math.radians(latitude))) * unit
    return round(WIDTH / 2 + math.radians(longitude) * unit, 1), round(EQUATOR - down, 1)


def country_of(name: str | None) -> str | None:
    """The code of the country that Discogs says a record was pressed in.

    Args:
        name (str | None): What Discogs says, which can be more than one country, such as "Europe" or
            "UK & Ireland".

    Returns:
        str | None: The code of two letters. None when it is not one country of now.
    """
    if not name:
        return None
    return DISCOGS.get(name) or _by_name().get(re.sub(r"\W", "", name).casefold())


@cache
def _by_name() -> dict:
    return {re.sub(r"\W", "", one["name"]).casefold(): code for code, one in countries().items() if one["name"]}
