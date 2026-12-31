"""What the collection is worth over time, by the estimates of Discogs that each load keeps."""

import datetime as dt
import math
import re

from db_operations import DBStorage

# In pixels. The page draws the wave this high, and as wide as there is room
HEIGHT = 260
# Free above and below the wave, and in percent at the left and the right
EDGE, SIDE = 14, 2
# The narrowest that a load and a date get. A page with more room spreads them
LOAD, DATE = 9, 75
MAX_AMOUNTS, MAX_DATES = 5, 6


class Value(DBStorage):
    """Reads what each load has kept of the value."""

    def last_load(self) -> dict | None:
        """When the last load began (`at`), and the `qty` of records that it found. None when there was none."""
        if not self.table_exists("collection_value"):
            return None
        at, qty = self.read_sql("SELECT MAX(dt_loaded), ARG_MAX(qty_collection_items, dt_loaded) FROM collection_value").row(0)
        return {"at": at, "qty": qty} if at else None

    def loads(self) -> dict:
        """The estimates in the currency of the last load.

        Returns:
            dict: The `loads` in the order of time, each with `at`, `qty` records, and the `low`,
                `middle` and `high` amount; the `currency` as Discogs writes it; `other_currency`,
                how many loads had another one, and `unreadable`, how many had no amounts.
        """
        sql = """
            SELECT dt_loaded, qty_collection_items, amt_minimum, amt_median, amt_maximum
            FROM collection_value ORDER BY dt_loaded
        """
        found = []
        rows = self.read_sql(sql).rows()
        for at, qty, *texts in rows:
            amounts = [read_amount(text) for text in texts]
            if None in amounts or len({currency for currency, _ in amounts}) != 1:
                continue
            low, middle, high = (amount for _, amount in amounts)
            found.append({"at": at, "qty": qty, "low": low, "middle": middle, "high": high, "currency": amounts[0][0]})
        currency = found[-1]["currency"] if found else None
        loads = [load for load in found if load["currency"] == currency]
        return {
            "loads": loads,
            "currency": currency,
            "other_currency": len(found) - len(loads),
            "unreadable": len(rows) - len(found),
        }


def read_amount(text: str | None) -> tuple | None:
    """Reads an amount as Discogs writes it, such as `€1,234.50`.

    Args:
        text (str | None): The amount.

    Returns:
        tuple | None: The currency as it is written, and the amount. None when it is no amount.
    """
    match = re.fullmatch(r"\s*([^\d\s.,-]+)\s*(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?\s*", text or "")
    if not match:
        return None
    return match[1], float(match[2].replace(",", "") + (match[3] or ""))


def money(amount: float, currency: str, cents: bool = False) -> str:
    """Writes an amount as Discogs does, without cents from a hundred on.

    Args:
        amount (float): The amount, not below zero.
        currency (str): The currency, such as `€` or `SEK`.
        cents (bool): Always with cents, for amounts that have to add up.
    """
    space = " " if currency[-1].isalpha() else ""
    return f"{currency}{space}{amount:,.{2 if cents or round(amount, 2) < 100 else 0}f}"


def way(change: float) -> str:
    """Whether an amount went `up` or `down`, or stayed the `same`: less than half a cent is nothing."""
    return "same" if abs(change) < 0.005 else "up" if change > 0 else "down"


def signed(change: float, currency: str, cents: bool = False) -> str:
    """Writes how much an amount changed, such as `+€12.50`.

    Args:
        change (float): The change.
        currency (str): The currency, such as `€` or `SEK`.
        cents (bool): Always with cents, for amounts that have to add up.
    """
    return {"up": "+", "down": "−", "same": ""}[way(change)] + money(abs(change), currency, cents)


def wave(loads: list) -> dict | None:
    """Works out the picture: a bar for each load, from the lowest to the highest estimate.

    Args:
        loads (list): The loads, as `Value.loads` gives them.

    Returns:
        dict | None: The `loads`, each with its place `x` in percent, how far its `bottom` and
            `middle_y` are from below and its `height`, in pixels, and the `left` and `width` in
            percent in which it is the closest one; the `amounts` and `dates` to go by; the `line`
            of the middle ones and the `band` around it, for an SVG of 100 by `height`; and the
            `width` it needs at least. None with fewer than two loads: then there is no line.
    """
    if len(loads) < 2:
        return None
    first, last = loads[0]["at"], loads[-1]["at"]
    seconds = (last - first).total_seconds() or 1
    amounts = _round_amounts(min(load["low"] for load in loads), max(load["high"] for load in loads))
    low, high = amounts[0], amounts[-1]

    def across(at: dt.datetime) -> float:
        return SIDE + (at - first).total_seconds() / seconds * (100 - 2 * SIDE)

    def up(amount: float) -> float:
        return EDGE + (amount - low) / (high - low) * (HEIGHT - 2 * EDGE)

    shown = [
        load | {
            "x": round(across(load["at"]), 3),
            "bottom": round(up(load["low"]), 1),
            "height": round(up(load["high"]) - up(load["low"]), 1),
            "middle_y": round(up(load["middle"]), 1),
        }
        for load in loads
    ]
    borders = [0, *((one["x"] + other["x"]) / 2 for one, other in zip(shown, shown[1:], strict=False)), 100]
    for load, left, right in zip(shown, borders, borders[1:], strict=False):
        load["left"], load["width"] = round(left, 3), round(right - left, 3)

    dates = _dates(first, last, across)

    def points(key: str, extra: str | None = None) -> list:
        return [f"{load['x']},{HEIGHT - load[key] - (load[extra] if extra else 0):.1f}" for load in shown]

    return {
        "loads": shown,
        "height": HEIGHT,
        "width": max(len(loads) * LOAD, len(dates) * DATE),
        "amounts": [{"amount": amount, "y": round(up(amount), 1)} for amount in amounts],
        "dates": dates,
        "line": " ".join(points("middle_y")),
        "band": " ".join(points("bottom", "height") + points("bottom")[::-1]),
    }


def _round_amounts(low: float, high: float) -> list:
    """Round amounts, a few, from below the lowest to above the highest."""
    size = 10 ** math.floor(math.log10(max(high - low, high / 100, 0.01)))
    for step in (part * size for part in (0.1, 0.2, 0.5, 1, 2, 5, 10)):
        start, end = math.floor(low / step), max(math.ceil(high / step), math.floor(low / step) + 1)
        if end - start < MAX_AMOUNTS:
            break
    return [round(number * step, 4) for number in range(start, end + 1)]


def _dates(first: dt.datetime, last: dt.datetime, across) -> list:
    """The moments to name: the first of a month or year, or else the first and the last load."""
    months = [
        dt.datetime(year, month, 1)
        for year in range(first.year, last.year + 1)
        for month in range(1, 13)
        if first <= dt.datetime(year, month, 1) <= last
    ]
    for step in (1, 2, 3, 6, 12, 24, 60, 120, 1200):
        named = [m for m in months if (m.year * 12 + m.month - 1) % step == 0]
        if len(named) <= MAX_DATES:
            break
    if len(named) < 2:
        return [{"text": f"{at.day} {at:%b %Y}", "x": round(across(at), 2)} for at in (first, last)]
    return [{"text": f"{m:%Y}" if step >= 12 else f"{m:%b %Y}", "x": round(across(m), 2)} for m in named]
