"""The musicians on the records as tracks on a tape: a block for each record, in the order of time."""

from .years import year_step

# How many musicians have a track
TRACKS = 12

# A year without a record is narrower than a record, but there: the years keep their order and place
EMPTY_YEAR = 0.4
# In pixels, for the narrowest that a record gets: a wider tape only leaves more room
RECORD, MIN_WIDTH = 15, 560
MAX_YEARS = 8


def tape(people: list, records: dict) -> dict | None:
    """Works out the picture.

    A record has the same place on each track, so who is on it together is above each other.

    Args:
        people (list): The musicians, each with the `credits` that count: an `id_release` and the
            `roles` on it.
        records (dict): The `title`, `year` and `artists` of each record, by its id.

    Returns:
        dict | None: The `tracks`, each a person with the `blocks` on it, with their place and size
            in percent, the `years` to go by, the `width` it needs at least and `without_year`, how
            many of the records are not on it. None when no record has a year.
    """
    ids = {credit["id_release"] for person in people for credit in person["credits"]}
    dated = sorted((records[id_]["year"], id_) for id_ in ids if records[id_]["year"])
    if not dated:
        return None
    places, starts, at = {}, {}, 0
    for year in range(dated[0][0], dated[-1][0] + 1):
        starts[year] = at
        of_year = [id_ for year_, id_ in dated if year_ == year]
        for id_ in of_year:
            places[id_] = at
            at += 1
        at += 0 if of_year else EMPTY_YEAR
    tracks = [
        {key: value for key, value in person.items() if key != "credits"}
        | {
            "blocks": [
                records[credit["id_release"]]
                | {
                    "id_release": credit["id_release"],
                    "roles": credit["roles"],
                    "x": round(places[credit["id_release"]] / at * 100, 3),
                }
                for credit in sorted(person["credits"], key=lambda c: places.get(c["id_release"], 0))
                if credit["id_release"] in places
            ]
        }
        for person in people
    ]
    return {
        "tracks": tracks,
        "size": round(100 / at, 3),
        "years": _years(starts, at),
        "width": round(max(at * RECORD, MIN_WIDTH)),
        "without_year": len(ids) - len(dated),
    }


def on_most(tape: dict) -> dict | None:
    """The record that the most of the musicians are on together, and of those the oldest.

    It is the example that the tape opens with: it shows that blocks above each other are one record.

    Args:
        tape (dict): As `tape` gives it.

    Returns:
        dict | None: The block of the record, with `who` is on it: each a `name_artist` and `roles`.
            None when no two are on one.
    """
    found = {}
    for person in tape["tracks"]:
        for block in person["blocks"]:
            record = found.setdefault(block["id_release"], block | {"who": []})
            record["who"].append({"name_artist": person["name_artist"], "roles": block["roles"]})
    most = min(found.values(), key=lambda one: (-len(one["who"]), one["year"], one["id_release"]))
    return most if len(most["who"]) > 1 else None


def _years(starts: dict, end: float) -> list:
    """The years to name: round ones, and not so close that they run into each other."""
    step = year_step(len(starts), MAX_YEARS)
    found = []
    for year, at in starts.items():
        x = at / end * 100
        if year % step == 0 and x < 96 and (not found or x - found[-1]["x"] > 7):
            found.append({"year": year, "x": round(x, 3)})
    return found or [{"year": next(iter(starts)), "x": 0}]
