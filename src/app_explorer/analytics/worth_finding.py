"""An album you miss that is worth finding, another each day, with why it would suit you."""

import datetime as dt
import random

from .discover import Discover
from .keep import keep

# At least so many take turns: those with the most reasons, and more when they are fewer than this
TURNS = 30
MOST_REASONS = 3


def what_is_missing(file_db: str, **choice) -> dict:
    """What is missing, as `Discover.missing` gives it, kept as long as nothing changes.

    Args:
        file_db (str): The database.
        **choice: What `Discover.missing` takes.
    """
    return keep("missed", file_db, lambda: Discover(file_db=file_db).missing(**choice), *sorted(choice.items()))


def worth_finding(file_db: str, day: dt.date, this: tuple | None = None, not_this: tuple | None = None) -> dict | None:
    """The album of a day, out of the best known that are missing.

    Args:
        file_db (str): The database.
        day (dt.date): The day.
        this (tuple | None): The type and the id of an album to give instead. When it is not among
            them, it is one at random.
        not_this (tuple | None): The album to give another one than, at random.

    Returns:
        dict | None: The release, as in `best` of `Discover.missing`, with its `reasons` as `reasons`
            gives them, whether it is that of the day (`is_today`), and whether there `is_another`.
            None when nothing is missing.
    """
    best = {(release["type"], release["id"]): release for release in what_is_missing(file_db)["best"]}
    if not best:
        return None
    of_today = _of_the_day(best, day)
    if this in best:
        chosen = this
    elif this or not_this:
        chosen = random.choice([key for key in best if key != not_this] or list(best))
    else:
        chosen = of_today
    return best[chosen] | {"reasons": reasons(best[chosen]), "is_today": chosen == of_today, "is_another": len(best) > 1}


def reasons(release: dict) -> list:
    """Why a release would suit the owner.

    Args:
        release (dict): The release, as in `best` of `Discover.missing`.

    Returns:
        list: The first few that are true: `wanted`, `person`, `records` and `known`.
    """
    return _all_reasons(release)[:MOST_REASONS]


def _all_reasons(release: dict) -> list:
    true = {
        "wanted": release["is_wanted"], "person": release["people"],
        "records": release["qty_records"], "known": release["qty_has"],
    }
    return [name for name, is_true in true.items() if is_true]


def _of_the_day(best: dict, day: dt.date) -> tuple:
    """Those with the most reasons take turns, but never with only a few of them."""
    by_reasons = sorted(best, key=lambda key: -len(_all_reasons(best[key])))
    least = len(_all_reasons(best[by_reasons[min(TURNS, len(by_reasons)) - 1]]))
    turns = [key for key in by_reasons if len(_all_reasons(best[key])) >= least]

    def order(of: dt.date) -> list:
        # Each gets a number of its own, so hiding another album does not change the one of today
        return sorted(turns, key=lambda key: random.Random(f"missing {of} {key}").random())

    first, *others = order(day)
    return others[0] if others and first == order(day - dt.timedelta(days=1))[0] else first
