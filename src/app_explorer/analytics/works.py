"""Everything an artist made: what you have and what you miss together, decade by decade."""

from itertools import groupby

SIZES = ("large", "middle", "small")


def works(records: list, releases: list) -> dict:
    """Puts the records of an artist and the list that Discogs has of their work together.

    Args:
        records (list): The records in the collection, as `Artists.records` gives them.
        releases (list): What the artist released, as `Artists.not_in_collection` gives `all` of it.

    Returns:
        dict: What is there to `have` and to `miss`, the best known of those first, and whether it
            `has_numbers`: how many people have a release. Each has an `id_release`, None for what
            is missed, a `title`, `year`, `url_cover`, `url_discogs`, `qty_has` and `size`.
    """
    have = {
        record["id_release"]: {**record, "url_discogs": None, "qty_has": None} for record in records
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
            "title": release["title"],
            "year": release["year"] or None,
            "url_cover": release["url_thumb"],
            "url_discogs": release["url_discogs"],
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
