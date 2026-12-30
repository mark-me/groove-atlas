"""Everything an artist made: what you have and what you miss together, decade by decade."""

from itertools import groupby

from .paging import QTY_PER_STEP, in_steps

SIZES = ("large", "middle", "small")


def works(records: list, releases: list) -> dict:
    """Puts the records of an artist and the list that Discogs has of their work together.

    Args:
        records (list): The records in the collection, as `Artists.records` gives them.
        releases (list): What the artist released, as `Artists.not_in_collection` gives `all` of it.

    Returns:
        dict: What is there to `have` and to `miss`, the best known of those first, and whether it
            `has_numbers`: how many people have a release. Each has an `id_release`, None for what
            is missed, which has a `type` and `id` at Discogs, a `title`, `year`, `url_cover`, `url_discogs`, `album` (for the
            address of its page), `is_wanted`, `qty_has` and `size`.
    """
    have = {
        record["id_release"]: {**record, "url_discogs": None, "album": None, "qty_has": None} for record in records
    }
    albums = {}
    for record in records:
        albums.setdefault(("master", record["id_master"]), []).append(record["id_release"])
        albums[("release", record["id_release"])] = [record["id_release"]]
    miss = []
    for release in releases:
        id_owned = release["id_release_owned"]
        item = {
            "id_release": id_owned,
            "type": release["type"],
            "id": release["id_master"],
            "title": release["title"],
            "year": release["year"] or None,
            "url_cover": release["url_thumb"],
            "url_discogs": release["url_discogs"],
            "album": release["album"],
            "is_wanted": release["is_wanted"],
            # A database from before the numbers were kept has no such column
            "qty_has": release.get("qty_has"),
        }
        if id_owned is None:
            miss.append(item)
            continue
        # The record can be under another name than that of the artist
        for id_release in albums.get((release["type"], release["id_master"])) or [id_owned]:
            known = have.setdefault(id_release, item | {"id_release": id_release})
            known["qty_has"] = max(known["qty_has"] or 0, item["qty_has"] or 0) or None
    found = {"have": list(have.values()), "miss": miss}
    found["has_numbers"] = _add_sizes(found["have"] + miss)
    return found


def _add_sizes(items: list) -> bool:
    """Gives a third of the items each size, the best known the largest. Says if any is known."""
    numbers = sorted((item["qty_has"] for item in items if item["qty_has"]), reverse=True)
    # As many people is as large, so what counts is how many are better known
    places = {number: numbers.index(number) for number in set(numbers)}
    for item in items:
        if item["qty_has"] and len(places) > 1:
            item["size"] = SIZES[places[item["qty_has"]] * 3 // len(numbers)]
        else:
            item["size"] = "middle"
    return bool(numbers)


def by_decade(items: list) -> list:
    """Divides releases over the decades.

    Args:
        items (list): The releases, each with a `year`, which can be None, and a `title`.

    Returns:
        list: Each decade with something in it, with its `name` and `items` by year and title. What
            has no year comes last.
    """

    def decade(item: dict) -> float:
        return item["year"] // 10 * 10 if item["year"] else float("inf")

    ordered = sorted(items, key=lambda item: (decade(item), item["year"] or 0, (item["title"] or "").casefold()))
    return [
        {"name": f"{start}s" if start != float("inf") else "Without a year", "items": list(some)}
        for start, some in groupby(ordered, key=decade)
    ]


def choose_work(found: dict, chosen: str | None = None, qty: int = QTY_PER_STEP) -> dict:
    """Chooses what to show of the work of an artist.

    Args:
        found (dict): All of it, as `works` gives it.
        chosen (str | None): `have` or `miss`. Anything else is all of it, and so is a choice when
            there is nothing to miss.
        qty (int): How many to show of what is missed. Rounded up to a whole number of steps.

    Returns:
        dict: The `decades` to show, what is `chosen`, how many there are to have (`qty_have`) and
            to miss (`qty_miss`), how many of the last are shown (`qty_shown`), `more`: how many to
            show next, or None when all are there, and `has_numbers`.
    """
    chosen = chosen if found["miss"] and chosen in ("have", "miss") else None
    missed, more = ([], None) if chosen == "have" else in_steps(found["miss"], qty)
    return {
        "decades": by_decade(([] if chosen == "miss" else found["have"]) + missed),
        "chosen": chosen,
        "qty_have": len(found["have"]),
        "qty_miss": len(found["miss"]),
        "qty_shown": len(missed),
        "more": more,
        "has_numbers": found["has_numbers"],
    }
