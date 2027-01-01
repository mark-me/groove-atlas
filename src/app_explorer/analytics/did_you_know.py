"""Did you know?: one sentence on the first page about the collection, another each day, and where to see it.

Each find has the number of the page it leads to, from what that page counts.
"""

import datetime as dt
import random
from collections import defaultdict

from app_explorer.discogs_extractor.albums import Albums
from app_explorer.instruments import SECTION_OF, key_of

from .duos import QTY_PER_PAGE, Duos, one_after_another
from .instruments import Instruments
from .keep import is_kept, keep
from .people import People
from .plants import Plants
from .pressings import Pressings, records_of
from .songs import Songs
from .studios import Studios

# What stands out: a song by so many artists on so many albums, a studio of so many albums, an instrument on so few, someone
# who plays for so many artists, a plant of so many records that are all from before a year, and so many records of a kind
SONG_ARTISTS, SONG_ALBUMS, STUDIO_ALBUMS = 6, 3, 4
INSTRUMENT_ALBUMS = range(4, 16)
PERSON_ARTISTS, PLANT_RECORDS, PLANT_BEFORE, SPECIAL_RECORDS = 6, 6, 2000, 4
# With fewer the same few would come by all the time
QTY_LEAST = 10
# So many covers are next to it
QTY_COVERS = 4
# The kinds of `vinyl.KINDS` that are out of the ordinary. Of a colour, a limited edition and the like there are many
SPECIAL = {
    "picture-disc": ("is a picture disc", "are picture discs"),
    "mistake": ("was printed or pressed with a mistake", "were printed or pressed with a mistake"),
    "etched": ("is etched, or has music on one side only", "are etched, or have music on one side only"),
    "promo": ("was never meant for the shop", "were never meant for the shop"),
}
# The words in the name of an instrument that keep their capital in a sentence
NAMES = {"Fender", "Rhodes", "Wurlitzer", "Hammond", "English", "French", "Moog", "Mellotron", "Chamberlin", "Martenot"}
_WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")


def did_you_know(file_db: str, day: dt.date, not_this: str | None = None) -> dict | None:
    """The find of a day.

    Args:
        file_db (str): The database.
        day (dt.date): The day.
        not_this (str | None): The `key` of the find to give another than, at random, and of another kind as long as there is one.
            Empty for that of the day.

    Returns:
        dict | None: The find, as `Finds.all` gives it, with the first of its `records` by year instead of all. None when
            there are fewer than `QTY_LEAST`. Only `is_to_come` when nobody asked and the finds of this load are not worked
            out yet, as that takes longer than the page.
    """
    if not_this is None and not is_kept("did you know", file_db):
        return {"is_to_come": True}
    finds = keep("did you know", file_db, lambda: in_turn(Finds(file_db).all()))
    if len(finds) < QTY_LEAST:
        return None
    find = finds[day.toordinal() % len(finds)]
    if not_this:
        kind = next((one["kind"] for one in finds if one["key"] == not_this), None)
        find = random.choice([one for one in finds if one["kind"] != kind] or [one for one in finds if one["key"] != not_this])
    return find | {"records": keep("covers of a find", file_db, lambda: _covers(file_db, find["records"]), find["key"])}


def _covers(file_db: str, ids: set) -> list:
    """The first of these records by year, those with a cover before the others."""
    records = records_of(Pressings(file_db=file_db), sorted(ids))
    return sorted(records, key=lambda one: (not one["url_cover"], one["year"] or 9999, one["id_release"]))[:QTY_COVERS]


def in_turn(finds: list) -> list:
    """The finds in the order in which they come, one each day, and then from the start again.

    Args:
        finds (list): The finds, each with a `key` and a `kind`.

    Returns:
        list: The same finds, always in the same order, each kind spread over all days. Two of a kind are only next to
            each other when that kind has more than half of them. The last one is next to the first.
    """
    by_kind = defaultdict(list)
    for find in sorted(finds, key=lambda find: find["key"]):
        by_kind[find["kind"]].append(find)
    at = []
    for kind, some in by_kind.items():
        chance = random.Random(kind)
        chance.shuffle(some)
        start = chance.random()
        at += [((number + start) / len(some), kind, find) for number, find in enumerate(some)]
    order = [find for *_, find in sorted(at, key=lambda one: one[:2])]
    kinds = [find["kind"] for find in order]
    # Each move takes away one place where two of a kind meet, and makes no new one
    while True:
        twice = next((i for i, kind in enumerate(kinds) if kind == kinds[i - 1]), None)
        if twice is None or len(order) < 2:
            return order
        kind = kinds[twice]
        to = next((i for i in range(len(kinds)) if kind not in (kinds[i], kinds[i - 1])), None)
        if to is None:
            return order
        find = order.pop(twice)
        to -= to > twice
        order.insert(to, find)
        kinds = [find["kind"] for find in order]


class Finds:
    """Finds what stands out in the collection, each kind by the numbers of its own page."""

    def __init__(self, file_db: str) -> None:
        """Initializes Finds with database information.

        Args:
            file_db (str): The path to the database file.
        """
        self.file_db = file_db

    def all(self) -> list:
        """All finds.

        Returns:
            list: Each a `key`, its `kind`, the sentence (`text`), where it is `of` in the menu, the `endpoint` of its page with
                what that is `asked`, and the `records` it is about.
        """
        return [
            {"kind": kind, "of": of} | find
            for kind, of, some in (
                ("song", "Songs", self._songs()),
                ("studio", "Places, Studios and halls", self._studios()),
                ("instrument", "People, By instrument", self._instruments()),
                ("duo", "People, Duos", self._duos()),
                ("person", "People", self._people()),
                ("plant", "Places, Pressing plants", self._plants()),
                ("special", "Rare and wanted, Special pressings", self._special()),
            )
            for find in some
        ]

    def _songs(self) -> list:
        db = Songs(file_db=self.file_db)
        found = [song for song in db.all() if song["qty_artists"] >= SONG_ARTISTS and song["qty_albums"] >= SONG_ALBUMS]
        if not found:
            return []
        on = defaultdict(set)
        for id_song, id_release in db.read_sql("SELECT id_song, id_release FROM song_track WHERE is_shown").iter_rows():
            on[id_song].add(id_release)
        return [_find(f"song {one['key']}", song(one["title"], one["qty_artists"]), "song", on[one["id_song"]], key=one["key"]) for one in found]

    def _studios(self) -> list:
        return [
            _find(f"studio {id_}", studio(room["name"], len(room["recorded"])), "studio", room["recorded"], id_studio=id_)
            for id_, room in Studios(file_db=self.file_db).rooms().items() if len(room["recorded"]) >= STUDIO_ALBUMS
        ]

    def _instruments(self) -> list:
        db = Instruments(file_db=self.file_db)
        albums = {name: set().union(*who.values()) for name, who in db.players().items() if SECTION_OF[name] != "Voices"}
        return [
            _find(f"instrument {name}", instrument(name, len(on)), "instrument", on, key=key_of(name))
            for name, on in albums.items() if len(on) in INSTRUMENT_ALBUMS
        ]

    def _duos(self) -> list:
        db = Duos(file_db=self.file_db)
        if not db.has_any():
            return []
        finds = []
        for number, one in enumerate(db.pairs()):
            first, second = one["pair"]
            finds.append(_find(
                f"duo {first} {second}", duo(one["names"], one["qty_artists"]), "duos", one["albums"],
                page=number // QTY_PER_PAGE + 1, _anchor=f"duo-{first}-{second}",
            ))
        return finds

    def _people(self) -> list:
        db = People(file_db=self.file_db)
        leaders = {}
        albums = Albums(file_db=self.file_db)
        for album, by in albums.leaders().items():
            leaders[albums.first[album]] = by
        finds = []
        for one in db.without_own_record():
            qty_artists = one_after_another([leaders.get(id_, set()) for id_ in sorted(one["records"])])
            if qty_artists >= PERSON_ARTISTS:
                finds.append(_find(f"person {one['id_artist']}", person(one["name_artist"], len(one["records"])), "person", one["records"], id_artist=one["id_artist"]))
        return finds

    def _plants(self) -> list:
        finds = []
        for id_, one in Plants(file_db=self.file_db).plants().items():
            years = list(one["records"].values())
            # One without a year can be from any
            if len(years) >= PLANT_RECORDS and all(years) and max(years) < PLANT_BEFORE:
                finds.append(_find(f"plant {id_}", plant(one["name"], len(years), min(years), max(years)), "plant", one["records"], id_plant=id_))
        return finds

    def _special(self) -> list:
        by_kind = Pressings(file_db=self.file_db).by_kind()
        return [
            _find(f"special {kind}", special(kind, len(by_kind[kind])), "figures_rare", by_kind[kind], pressing=kind, _anchor="special")
            for kind in SPECIAL if len(by_kind[kind]) >= SPECIAL_RECORDS
        ]


def _find(key: str, text: str, endpoint: str, records, /, **asked) -> dict:
    return {"key": key, "text": text, "endpoint": endpoint, "asked": asked, "records": set(records)}


def song(title: str, qty: int) -> str:
    """The sentence about a song by so many artists."""
    return f"You have “{title}” by {_many(qty, 'artist')}."


def studio(name: str, qty: int) -> str:
    """The sentence about a studio where so many albums were recorded."""
    return f"{_of_your(qty, 'album')} {'was' if qty == 1 else 'were'} recorded in {'this' if qty == 1 else 'the same'} place: {_ended(name)}"


def instrument(name: str, qty: int) -> str:
    """The sentence about an instrument on so many albums."""
    called = " ".join(word if word in NAMES else word.lower() for word in name.split(" "))
    return f"You can hear the {called} on {_of_your(qty, 'album').lower()}."


def duo(names: list, qty: int) -> str:
    """The sentence about two who played together for so many artists."""
    return f"{names[0]} and {names[1]} played together for {_number(qty)} of your artists."


def person(name: str, qty: int) -> str:
    """The sentence about someone who plays on so many albums by others."""
    return f"{name} plays on {_of_your(qty, 'album').lower()} by others, and you have none under their own name."


def plant(name: str, qty: int, first: int, last: int) -> str:
    """The sentence about a plant that pressed so many records, from the first year to the last."""
    when = f"in {first}" if first == last else f"between {first} and {last}"
    return f"{_of_your(qty, 'record')} {'comes' if qty == 1 else 'come'} from {name}, {'' if qty == 1 else 'all '}pressed {when}."


def special(kind: str, qty: int) -> str:
    """The sentence about so many records of a kind of special pressing."""
    return f"{_of_your(qty, 'record')} {SPECIAL[kind][qty != 1]}."


def _number(qty: int) -> str:
    return _WORDS[qty] if qty < len(_WORDS) else f"{qty:,}"


def _many(qty: int, what: str) -> str:
    return f"{_number(qty)} {what}{'' if qty == 1 else 's'}"


def _of_your(qty: int, what: str) -> str:
    return f"{_number(qty).capitalize()} of your {what}s"


def _ended(name: str) -> str:
    """A name at the end of a sentence, such as "Atlantic Studios, Inc.", with one dot."""
    return name if name.endswith(".") else f"{name}."
