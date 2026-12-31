"""Makes the outline of the countries for the map of Places: src/app_explorer/static/world.json.

By hand, as it changes when the borders of the world do, or how the map is drawn. The outline is that
of Natural Earth, in the public domain, in the form that `world-atlas` gives it.

    curl -L -o countries-50m.json https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-50m.json
    uv run --with pycountry python world_outline.py countries-50m.json

Per country, by its code of two letters: its `name`, and when it is large enough to see its outline
`d`, in tenths of a unit of the map, and `at`, the middle of its largest part.
"""

import importlib.util
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import pycountry

HERE = Path(__file__).resolve().parent
APP = HERE.parent / "src" / "app_explorer"
# By its file, as importing the package makes the whole app
_spec = importlib.util.spec_from_file_location("world", APP / "world.py")
_world = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_world)
project = _world.project

# Points closer than this are one, and what is smaller than this is left out. In units of the map
NEAR, SMALLEST = 0.7, 0.4
# Its part of the world would only make the map higher
LEFT_OUT = "AQ"
# The code for land that is no country by the list of codes, such as Somaliland
NO_COUNTRY = "-"
# Where the names of both sources are long, or not the usual ones
NAMES = {"US": "United States", "CG": "Congo", "BQ": "Bonaire", "FK": "Falkland Islands",
         "CD": "DR Congo", "VG": "British Virgin Islands", "VI": "US Virgin Islands"}


def lines_of(topology: dict) -> list:
    """The lines that the borders are made of, in degrees."""
    scale, move = topology["transform"]["scale"], topology["transform"]["translate"]
    lines = []
    for arc in topology["arcs"]:
        x = y = 0
        line = []
        for dx, dy in arc:
            x, y = x + dx, y + dy
            line.append((x * scale[0] + move[0], y * scale[1] + move[1]))
        lines.append(line)
    return lines


def ring(ids: list, lines: list) -> list:
    """One border on the map: a line backwards has the number of its opposite."""
    points = []
    for i in ids:
        line = lines[i] if i >= 0 else lines[~i][::-1]
        points += line[1:] if points else line
    if max(x for x, _ in points) - min(x for x, _ in points) > 180:
        # The far east of Russia is past the edge of the map, and not at the other side of it
        points = [(x + 360 if x < 0 else x, y) for x, y in points]
    kept = []
    for spot in (project(*point) for point in points):
        if not kept or math.dist(spot, kept[-1]) >= NEAR:
            kept.append(spot)
    return kept


def middle(points: list) -> tuple[float, tuple]:
    """How large a border is around, and where its middle is."""
    area = x_all = y_all = 0
    for (x, y), (u, v) in zip(points, points[1:] + points[:1]):
        cross = x * v - u * y
        area, x_all, y_all = area + cross, x_all + (x + u) * cross, y_all + (y + v) * cross
    return abs(area) / 2, (round(x_all / 3 / area, 1), round(y_all / 3 / area, 1)) if area else (0, 0)


def path(points: list) -> str:
    """The border as SVG has it: where it begins, and from there each step, in tenths."""
    tenths = [(round(x * 10), round(y * 10)) for x, y in points]
    steps = " ".join(f"{u - x} {v - y}" for (x, y), (u, v) in zip(tenths, tenths[1:]))
    return f"M{tenths[0][0]} {tenths[0][1]}l{steps}z".replace(" -", "-")


def outline(topology: dict) -> dict:
    """The countries, by their code. Land that has none is together, without a name, or it would be a hole."""
    lines = lines_of(topology)
    found = {one.alpha_2: {"name": getattr(one, "common_name", one.name)} for one in pycountry.countries}
    borders = defaultdict(list)
    largest = {}
    for shape in topology["objects"]["countries"]["geometries"]:
        name = shape["properties"]["name"]
        country = pycountry.countries.get(numeric=str(shape.get("id", "")).zfill(3))
        code = country.alpha_2 if country else {"Kosovo": "XK"}.get(name, NO_COUNTRY)
        if code == LEFT_OUT or not shape.get("arcs"):
            continue
        parts = [shape["arcs"]] if shape["type"] == "Polygon" else shape["arcs"]
        around = [points for points in (ring(part[0], lines) for part in parts) if len(points) > 2]
        around = [points for points in around if middle(points)[0] >= SMALLEST]
        borders[code] += around
        # Islands far away can have the code of their country, and a name of their own
        size = sum(middle(points)[0] for points in around)
        if size >= largest.get(code, 0) and code != NO_COUNTRY:
            largest[code] = size
            if "." not in name:
                found.setdefault(code, {})["name"] = name
    for code, around in borders.items():
        if around:
            found.setdefault(code, {"name": ""})
            found[code] |= {"d": "".join(map(path, around)), "at": max(map(middle, around))[1]}
    return {code: one | {"name": NAMES.get(code, one["name"])} for code, one in found.items()}


if __name__ == "__main__":
    file = APP / "static" / "world.json"
    file.write_text(json.dumps(outline(json.loads(Path(sys.argv[1]).read_text())), ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n")
    print(f"{file}: {file.stat().st_size:,} bytes")
