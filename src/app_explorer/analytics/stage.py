"""The drawing of the instruments on a stage: half circles with the sections, from the voices in front to the drums at the back."""

import math

# The rows from front to back, each with its sections from left to right and how many instruments fit there
ROWS = (
    (("Voices", 3), ("Electric and strange", 2)),
    (("Strings", 4), ("Guitars", 6)),
    (("Keys", 8), ("Woodwinds", 7)),
    (("Basses", 3), ("Brass", 5), ("Drums and percussion", 10)),
)
WIDTH, HEIGHT = 1210, 645
# In the middle of the front, from which the rows go around
_X, _Y = 605, 595
# The first row, how much further each next one is, and how thick a row is
_FIRST, _NEXT, THICK = 165, 123, 112
# A circle is from this small, with the largest this large. From this size on the number fits in it
_SMALL, _LARGE, _WITH_NUMBER = 8, 36, 12
# What the name of a section takes, in the room of an instrument
_FOR_THE_NAME = 1.35
# A longer name goes over two lines
_LETTERS = 11


def stage(sections: list) -> dict:
    """Works out the drawing.

    Args:
        sections (list): Each a `name` and its `instruments`, those on the most albums first, with a `name`, a `key` and `qty`.

    Returns:
        dict: The `width` and `height`, how `thick` a row is, and the `sections` that have an instrument: each its `path`,
            the lines of its name with their place, and its `instruments` with `x`, `y`, `r`, whether the number fits
            (`has_number`) and the lines of their name.
    """
    by_name = {section["name"]: section["instruments"] for section in sections}
    most = max((one["qty"] for some in by_name.values() for one in some), default=1)
    found = []
    for number, row in enumerate(ROWS):
        radius = _FIRST + number * _NEXT
        shown = [(name, by_name.get(name, [])[:qty]) for name, qty in row]
        shown = [(name, some) for name, some in shown if some]
        room = sum(len(some) + _FOR_THE_NAME for _, some in shown)
        # With a few instruments they stay as close together as with many
        step = min(math.pi * .985 / room, 150 / radius) if room else 0
        at = (math.pi - step * room) / 2
        for name, some in shown:
            wide = (len(some) + _FOR_THE_NAME) * step
            (left, top), (right, bottom) = _place(at + .012, radius), _place(at + wide - .012, radius)
            place = at + step * .62
            x, y = _place(place, radius)
            words = name.split(" and ")
            lines = [words[0], *(f"and {word}" for word in words[1:])]
            section = {
                "name": name,
                "path": f"M{left} {top}A{radius} {radius} 0 0 1 {right} {bottom}",
                "lines": [{"text": line, "x": x, "y": round(y + (i - (len(lines) - 1) / 2) * 17 + 5, 1)} for i, line in enumerate(lines)],
                "instruments": [],
            }
            for i, one in enumerate(some):
                x, y = _place(place + step * (1.23 + i), radius)
                size = round(_SMALL + (_LARGE - _SMALL) * math.sqrt(one["qty"] / most), 1)
                section["instruments"].append(one | {
                    "x": x, "y": round(y - 9, 1), "r": size, "has_number": size > _WITH_NUMBER,
                    "lines": [{"text": line, "y": round(y + size + 4 + n * 13, 1)} for n, line in enumerate(_lines(one["name"]))],
                })
            found.append(section)
            at += wide
    return {"width": WIDTH, "height": HEIGHT, "thick": THICK, "sections": found}


def _place(angle: float, radius: float) -> tuple[float, float]:
    """A place on a half circle, from the left (0) to the right (pi)."""
    return round(_X - math.cos(angle) * radius, 1), round(_Y - math.sin(angle) * radius, 1)


def _lines(name: str) -> list:
    first, _, last = name.rpartition(" ")
    return [first, last] if first and len(name) > _LETTERS else [name]
