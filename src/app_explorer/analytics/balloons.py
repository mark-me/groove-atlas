"""Whether what you bought gains or loses, as balloons above and below a horizon."""

import datetime as dt
import math

# In pixels. The horizon is halfway
HEIGHT, EDGE = 320, 34
# How many times the price the highest line can be, as many times above the horizon as below it
TIMES = (1.1, 1.25, 1.5, 2, 3, 5, 10, 20, 50, 100, 1000)
# The largest balloon, and the room for each, with up to so many of them
SIZES = ((40, 20, 26), (150, 15, 14), (500, 11, 7), (math.inf, 8, 4))
SMALLEST = 5
# The narrowest picture, and the room for a year below it
NARROW, YEAR = 240, 60


def balloons(changed: dict) -> dict:
    """Works out the picture, from the records that you added in the period.

    Since the first load, those are all records, as that is the start of what you had before it.

    Args:
        changed (dict): What `Prices.changed` gives.

    Returns:
        dict: The `items` in the order in which they were added, each with its place `x` in percent
            and `y` in pixels from below, its `radius`, how much it `changed` as a part of its first
            price, and the `reach` of the string to the horizon. How many there are (`qty`), how many
            went `up`, `down` or stayed the `same`, and how many have no price (`without_price`). The
            amounts `then` and `now` of all together, the `lines` to go by, the `years`, and the
            `height`, `horizon` and least `width` of the picture.
    """
    copies = [copy for copy in changed["copies"] if changed["chosen"] == "first" or copy["dt_first"] > changed["since"]]
    # Nothing is so many times as much as zero
    priced = [copy for copy in copies if copy["price_first"] and copy["price_now"]]
    # Those without a date go first
    priced.sort(key=lambda copy: (copy["added"] or dt.date.min, copy["id_instance"]))
    largest, room = next((size, room) for most, size, room in SIZES if len(priced) <= most)
    dearest = max((copy["price_now"] for copy in priced), default=1)
    times = max((_times(copy) for copy in priced), default=1)
    limit = next((step for step in TIMES if step >= times), times)
    horizon = HEIGHT / 2

    def up(ratio: float) -> float:
        # Twice as much is as far up as half as much is down
        return round(horizon + math.log(ratio) / math.log(limit) * (horizon - EDGE), 1)

    items = []
    for place, copy in enumerate(priced):
        ratio = copy["price_now"] / copy["price_first"]
        y = up(ratio)
        items.append(copy | {
            "x": round((place + 0.5) / len(priced) * 100, 3),
            "y": y,
            "radius": round(max(largest * math.sqrt(copy["price_now"] / dearest), SMALLEST), 1),
            "reach": round(abs(y - horizon), 1),
            "changed": ratio - 1,
            "way": _way(copy),
        })
    width = max(len(priced) * room, NARROW)
    years = _years(items, apart=YEAR / width * 100)
    ways = [item["way"] for item in items]
    middle = next((step for step in TIMES if step >= math.sqrt(limit)), limit)
    steps = sorted({limit, middle} if middle < limit else {limit})
    return {
        "items": items,
        "qty": len(copies),
        "up": ways.count("up"),
        "down": ways.count("down"),
        "same": ways.count("same"),
        "without_price": len(copies) - len(priced),
        "then": sum(copy["price_first"] for copy in priced),
        "now": sum(copy["price_now"] for copy in priced),
        "lines": [{"part": ratio - 1, "y": up(ratio)} for step in steps for ratio in (step, 1 / step)],
        "years": years,
        "height": HEIGHT,
        "horizon": horizon,
        "width": width,
    }


def _way(copy: dict) -> str:
    """Whether a price went up, down, or stayed the same."""
    change = copy["price_now"] - copy["price_first"]
    return "same" if abs(change) < 0.005 else "up" if change > 0 else "down"


def _times(copy: dict) -> float:
    """How many times as much or as little a price is."""
    ratio = copy["price_now"] / copy["price_first"]
    return max(ratio, 1 / ratio)


def _years(items: list, apart: float) -> list:
    """The years to name, each at the first record added in it, and so much apart in percent."""
    firsts = {}
    for item in items:
        if item["added"]:
            firsts.setdefault(item["added"].year, item["x"])
    named = []
    for year, x in firsts.items():
        if not named or x - named[-1]["x"] >= apart:
            named.append({"year": year, "x": x})
    return named
