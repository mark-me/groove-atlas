"""The search from every page: all that the app has a page for, by its name."""

import re

from app_explorer.compare import folded

from .instruments import Instruments
from .keep import keep
from .label_names import labels_of
from .people import People
from .plants import Plants
from .songs import Songs
from .stars import Stars
from .studios import Studios
from .tuner import Tuner, artists_of, records_of

# The kinds in the order of the page, by their name in the address
KINDS = {
    "artists": "Artists", "records": "Records", "people": "People on your albums", "songs": "Songs", "labels": "Labels",
    "instruments": "Instruments", "studios": "Studios", "plants": "Pressing plants",
}
# So many of each kind are shown over a page, on the first page, and of one kind by itself
QTY_OVER, QTY_FOUND, QTY_OF_KIND = 4, 12, 240


def best_first(found: list, name: str, text: str) -> list:
    """Puts what starts with the text first, then what has a word that does, then the rest.

    Args:
        found (list): What was found, in an order that stays among equals.
        name (str): The key of the name that was searched.
        text (str): The text that was searched for.

    Returns:
        list: The same, in the new order.
    """
    text = text.lower()

    def place(item: dict) -> int:
        lower = item[name].lower()
        return 0 if lower.startswith(text) else 1 if f" {text}" in lower else 2

    return sorted(found, key=place)


def titled(records: dict, text: str) -> list:
    """The albums with a text in the title of any of their pressings, the best match first.

    Args:
        records (dict): The albums, as `Tuner.records` gives them.
        text (str): The text.
    """
    found = [record for record in records.values() if any(text.lower() in title.lower() for title in record["titles"])]
    return best_first(found, "title", text)


def search(file_db: str, text: str, kind: str | None = None, qty: int = QTY_FOUND) -> dict | None:
    """Finds all that has every word of a text in its name, at the start of a word.

    Args:
        file_db (str): The database.
        text (str): The text.
        kind (str | None): The one kind to give, of `KINDS`. All of them without one that is there.
        qty (int): How many to give of each kind, when there is more than one.

    Returns:
        dict | None: The `text`, the one `kind` or None, how many were found (`qty`), and the `kinds` with any: those with a name that is
            exactly the text first. Each has its `key`, its `name`, how many there are (`qty`), and the first as `found`: those with
            exactly that name, then what starts with the text, then what is on the most albums. `_names` says what each has,
            and `parts` is its name in pieces, each with whether that was searched for. None without a text.
    """
    text = text.strip()
    if not text:
        return None
    kind = kind if kind in KINDS else None
    asked = folded([text])[text]
    words = [f" {word}" for word in asked.split()]
    kinds = []
    for key, names in keep("names", file_db, lambda: _names(file_db)).items():
        # Of a record with pressings by several titles, one of those has to have all words
        found = [(titles, one) for one in names if (titles := [title for title in one["titles"] if all(word in title for word in words)])]
        if not found or kind not in (None, key):
            continue
        found.sort(key=lambda pair: (
            f" {asked}" not in pair[0], not any(title.startswith(f" {asked}") for title in pair[0]), -pair[1]["qty"], pair[1]["titles"][0], str(pair[1]["id"]),
        ))
        kinds.append({
            "key": key, "name": KINDS[key], "qty": len(found), "is_exact": f" {asked}" in found[0][0],
            "found": [one for _, one in found[:QTY_OF_KIND if kind else qty]],
        })
    kinds.sort(key=lambda one: not one["is_exact"])
    shown = [one for some in kinds for one in some["found"]]
    parts = _marked([one["name"] for one in shown], asked.split())
    for some in kinds:
        some["found"] = [one | {"parts": parts[one["name"]]} for one in some["found"]]
    return {"text": text, "kind": kind, "qty": sum(one["qty"] for one in kinds), "kinds": kinds}


def _names(file_db: str) -> dict:
    """All that can be found, per kind of `KINDS`.

    Returns:
        dict: Each has an `id` for the address of its page, its `name`, the `titles` it is found by, as `folded` gives them with a space
            in front, on how many albums it is (`qty`; for a plant how many records it pressed), what else to say `about` it, and its `picture`, None without one.
            An artist has whether the explorer can leave from them too (`can_fly`).
    """
    records = records_of(file_db)
    artists = artists_of(records)
    Tuner(file_db=file_db).add_pictures(artists)
    doors = Stars(file_db).of_artists()
    found = {
        "artists": [_one(one["id_artist"], one["name"], one["qty"], picture=one["url_image"]) | {"can_fly": one["id_artist"] in doors} for one in artists],
        "records": [
            _one(
                id_release, one["title"], 1, picture=one["url_cover"], titles=one["titles"],
                about=", ".join([*(artist["name"] for artist in one["artists"]), *([str(one["year"])] if one["year"] else [])]),
            )
            for id_release, one in records.items()
        ],
        # An artist in the collection has one page, so they are not here as well
        "people": [_one(one["id_artist"], one["name_artist"], one["qty_records"]) for one in People(file_db=file_db).named("")],
        "songs": [
            _one(one["key"], one["title"], one["qty_albums"], about=f"by {', '.join(one['writers'])}" if one["writers"] else "")
            for one in Songs(file_db=file_db).all()
        ],
        "labels": [_one(one["id_label"], one["name"], one["qty_albums"]) for one in labels_of(Tuner(file_db=file_db))],
        "instruments": [
            _one(one["key"], one["name"], one["qty"]) for some in Instruments(file_db=file_db).on_stage()["sections"] for one in some["instruments"]
        ],
        "studios": [_one(one["id_studio"], one["name"], one["qty"]) for one in Studios(file_db=file_db).all()],
        "plants": [_one(one["id_plant"], one["name"], one["qty"]) for one in Plants(file_db=file_db).all()],
    }
    words = folded([title for some in found.values() for one in some for title in one["titles"]])
    for some in found.values():
        for one in some:
            one["titles"] = [f" {words[title]}" for title in one["titles"]]
    return found


def _one(id_, name: str, qty: int, about: str = "", picture: str | None = None, titles=()) -> dict:
    return {"id": id_, "name": name or "", "qty": qty, "about": about, "picture": picture, "titles": list(dict.fromkeys(filter(None, (name, *titles)))) or [""]}


def _marked(names: list, words: list) -> dict:
    """Names in pieces, each with whether it is the start of a word that was searched for.

    Args:
        names (list): The names.
        words (list): The words that were searched for, as they are compared.
    """
    pieces = {name: re.findall(r"[\w.'’‘`´]+|[^\w.'’‘`´]+", name) for name in names}
    # How much of a word as it is written is the word as it was typed: "J.J" of "J.J." is "jj"
    starts = folded([piece[:end] for some in pieces.values() for piece in some for end in range(1, len(piece) + 1)])
    marked = {}
    for name, some in pieces.items():
        parts = marked[name] = []
        for piece in some:
            end = max((next((end for end in range(1, len(piece) + 1) if starts[piece[:end]] == word), 0) for word in words), default=0)
            parts += [part for part in ((piece[:end], True), (piece[end:], False)) if part[0]]
    return marked
