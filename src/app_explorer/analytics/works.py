"""What an artist released as a picture: from left to right in time, the best known highest."""

import math

# With fewer, a list says it all
MIN_RELEASES = 3

# In pixels, for the narrowest that the picture gets: a wider one only leaves more room
HEIGHT = 340
MIN_WIDTH = 640
# Free at the sides, so nothing at the edge is cut off. At the left are the numbers of people
SIDE, LEFT = 24, 56
# How many releases make the circles small, and how large they are with the space between them
MANY = 150
SPACE, SPACE_MANY = 17, 11

# At most this many titles, for the best known of twice as many
TITLES = 14
TITLE_LENGTH = 24
CHARACTER, LINE = 7, 16


def chart(releases: list) -> dict | None:
    """Works out the picture.

    Args:
        releases (list): What the artist released, those that most people have first. Each with a
            `title`, `year`, `qty_has` and `id_release_owned`.

    Returns:
        dict | None: The `releases` in the order of time, each with an `x` in percent, a `y` in
            pixels from the bottom, and `side`: where its title goes, or None. Also the lines for
            the `years` and for how many `people`, the `width` it needs at least, how many are
            `without_year`, and `has_numbers`. None when there is too little to show.
    """
    dated = [release for release in releases if release["year"]]
    if len(dated) < MIN_RELEASES:
        return None
    space = SPACE_MANY if len(dated) > MANY else SPACE
    top = max(math.log10(max(release.get("qty_has") or 1, 1)) for release in dated)
    decades = max(math.ceil(top), 1)

    def height(people: int) -> float:
        return SIDE + math.log10(max(people, 1)) / decades * (HEIGHT - 2 * SIDE)

    has_numbers = any(release.get("qty_has") for release in dated)
    shown = [release | {"y": height(release.get("qty_has") or 1) if has_numbers else HEIGHT / 2} for release in dated]

    # A year is as wide as it needs for nothing to be on top of something else
    first, last = min(r["year"] for r in shown), max(r["year"] for r in shown)
    lefts, left = {}, 0
    for year in range(first, last + 1):
        columns = _columns([release for release in shown if release["year"] == year], space)
        lefts[year] = left
        for number, column in enumerate(columns):
            for release in column:
                release["x"] = left + number + 0.5
        left += max(len(columns), 1)
    width = max(left * space, MIN_WIDTH - LEFT - SIDE)
    for release in shown:
        release["x"] = LEFT + release["x"] / left * width
    total = width + LEFT + SIDE
    _add_titles(shown, space, total)

    for release in shown:
        release["x"], release["y"] = round(release["x"] / total * 100, 2), round(release["y"])
    shown.sort(key=lambda release: (release["year"], -(release.get("qty_has") or 0)))
    return {
        "releases": shown,
        "is_many": space == SPACE_MANY,
        "width": round(total),
        "height": HEIGHT,
        "years": [
            {"year": year, "x": round((LEFT + (lefts[year] + 0.5) / left * width) / total * 100, 2)}
            for year in _round_years(first, last)
        ],
        "people": [{"qty": 10**step, "y": round(height(10**step))} for step in range(decades + 1)] if has_numbers else [],
        "without_year": len(releases) - len(dated),
        "has_numbers": has_numbers,
    }


def _columns(releases: list, space: int) -> list:
    """Divides the releases of a year over columns, so that none is on another."""
    columns = []
    for release in sorted(releases, key=lambda release: -release["y"]):
        for column in columns:
            if column[-1]["y"] - release["y"] >= space:
                column.append(release)
                break
        else:
            columns.append([release])
    # Without numbers all are at one height: next to each other they take a lot of room, so stack them
    if len(columns) > 1 and len({release["y"] for release in releases}) == 1:
        high = max(int((HEIGHT - 2 * SIDE) // space), 1)
        rows = [column[0] for column in columns]
        columns = [rows[i : i + high] for i in range(0, len(rows), high)]
        for column in columns:
            for number, release in enumerate(column):
                release["y"] += (number - (len(column) - 1) / 2) * space
    return columns


def _round_years(first: int, last: int) -> list:
    """At most seven years to name, such as 1970, 1980 and 1990."""
    step = next(step for step in (1, 2, 5, 10, 20, 50, 100, 1000) if (last - first) // step < 7)
    return [year for year in range(first, last + 1) if year % step == 0] or [first]


def _add_titles(releases: list, space: int, width: float) -> None:
    """Gives the best known a title next to them, where there is room for it.

    Args:
        releases (list): The releases, the best known first, with their place in pixels.
        space (int): The room of a circle.
        width (float): The width of the picture.
    """
    taken = [_box(r["x"], r["y"], space, space) for r in releases]
    for release in releases:
        release["side"] = None
    left = TITLES
    for release in releases[: 2 * TITLES]:
        if not left:
            break
        text = release["title"] or ""
        long = min(len(text), TITLE_LENGTH) * CHARACTER
        away = (space + long) / 2 + 2
        x, y, up = release["x"], release["y"], (space + LINE) / 2
        places = (("right", x + away, y), ("left", x - away, y), ("above", x, y + up), ("below", x, y - up))
        for side, middle, height in places:
            box = _box(middle, height, long, LINE)
            if box[0] >= LEFT - SIDE and box[1] <= width and box[2] >= 0 and box[3] <= HEIGHT and not any(_touch(box, other) for other in taken):
                release["side"] = side
                taken.append(box)
                left -= 1
                break


def _box(x: float, y: float, width: float, height: float) -> tuple:
    return x - width / 2, x + width / 2, y - height / 2, y + height / 2


def _touch(one: tuple, other: tuple) -> bool:
    return one[0] < other[1] and other[0] < one[1] and one[2] < other[3] and other[2] < one[3]
