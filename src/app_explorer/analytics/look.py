"""Looking around in the universe: a galaxy that is opened, the card of an album, and an artist that is lit up."""

from app_explorer.missing import SQL_ALBUM
from app_explorer.names import NOBODY, plain_name
from app_explorer.roles import on_the_record
from db_operations import DBStorage

from .keep import keep
from .releases import Release
from .search import best_first
from .stars import Stars
from .universe import about, universe

# A galaxy that is opened is drawn as large as it fits: with fewer albums than this larger, up to so many times
MANY, ZOOM = 2500, 4
# With so much more room between the stars, an open one fits in
SPREAD = 1.35
# So many names while you type
QTY_NAMES = 12


class OnAlbums(DBStorage):
    """Reads who is on the albums of the universe."""

    def everyone(self) -> dict:
        """Who is on the albums, by the credits that count, and who they are by.

        Returns:
            dict: Per name without capitals the `name` and the ids of the releases that are a star
                (`albums`). Namesakes are together, as their names look the same.
        """
        sql = f"""
            WITH named AS (
                SELECT id_release, id_artist, name_artist, role FROM release_credits
                UNION SELECT id_release, id_artist, name_artist, role FROM release_track_artists
                UNION SELECT id_release, id_artist, NULL, NULL FROM release_artists
            )
            SELECT DISTINCT place.id_release, COALESCE(a.name_artist, named.name_artist) AS name, named.role
            FROM named
            INNER JOIN {SQL_ALBUM} pressing ON pressing.id_release = named.id_release
            INNER JOIN album_place place ON place.id_album = pressing.id_album
            LEFT JOIN artist a ON a.id_artist = named.id_artist
            WHERE named.id_artist NOT IN {NOBODY} AND name IS NOT NULL
            ORDER BY ALL
        """
        found = {}
        for id_release, name, role in self.read_sql(sql).rows():
            if role is None or on_the_record(role):
                name = plain_name(name)
                found.setdefault(name.casefold(), {"name": name, "albums": set()})["albums"].add(id_release)
        return found


def _everyone(file_db: str) -> dict:
    return keep("on_albums", file_db, OnAlbums(file_db).everyone)


def names_like(file_db: str, text: str) -> list:
    """The names of who is on the albums with a text in it, the best match first.

    Args:
        file_db (str): The database.
        text (str): The text. Without one there are none.
    """
    text = text.strip()
    if not text or not OnAlbums(file_db).table_exists("album_place"):
        return []
    found = [one for name, one in _everyone(file_db).items() if text.casefold() in name]
    found.sort(key=lambda one: (-len(one["albums"]), one["name"].casefold()))
    return [one["name"] for one in best_first(found, "name", text)[:QTY_NAMES]]


def look(file_db: str, whole: dict, id_galaxy: int | None, id_release: int | None, name: str, until: int | None = None, key: str = "") -> dict:
    """What there is to see of the universe.

    Args:
        file_db (str): The database.
        whole (dict): The universe, as `picture` in `home.py` gives it.
        id_galaxy (int | None): The galaxy to open. One that is not there, such as in an old
            bookmark, counts as None.
        id_release (int | None): The album to show a card of. Its galaxy opens too.
        name (str): The name of the artist to light up. Empty for nobody.
        until (int | None): The step of its growth to show, or the one closest to it. Only of the whole,
            with nothing opened or lit up.
        key (str): The `key` of the missed album to show a card of. Its galaxy opens too.

    Returns:
        dict: The `picture` to draw, as `universe` gives it, of all or of the galaxy that is open
            (`galaxy`, or None). The `card` of the album or None. The open star
            that is chosen is `missed`, as `OpenStars` gives it, and `has_missed` is whether there are any. `artist` is the name as it was asked, and
            `lit` who that is, or None: the `name`, the `albums` and in how many `galaxies` those are.
            `counts` has how many of those are in each part of the picture. `step` is that of the growth,
            or None.
    """
    where = {
        id_: (galaxy, group, id_ in group["outsiders"])
        for galaxy in whole["galaxies"] for group in galaxy["groups"] for id_ in group["core"] + group["outsiders"]
    }
    if id_release not in where and id_release not in whole["loose"]:
        id_release = None
    if id_release in where:
        galaxy = where[id_release][0]
    else:
        galaxy = next((g for g in whole["galaxies"] if g["id_galaxy"] == id_galaxy and id_release is None), None)
    missed = None
    if id_release is None:
        for one in whole["galaxies"]:
            chosen = next((star for star in whole["missed"].get(one["id_galaxy"], []) if star["key"] == key), None)
            if chosen:
                galaxy, missed = one, chosen
    # A small collection is one galaxy with one group: there is nothing more to see in it
    if len(whole["galaxies"]) == 1 and len(whole["galaxies"][0]["groups"]) == 1:
        galaxy = None
        # Only its open stars, which are not among all galaxies
        shown = whole["galaxies"][0] if whole["missed"] else None
    else:
        shown = galaxy
    if galaxy:
        # That of all galaxies says how many are missed too
        galaxy = galaxy | {"about": about(galaxy)}
    name = name.strip()
    lit = _everyone(file_db).get(name.casefold()) if name else None
    if lit:
        lit = lit | {"galaxies": len({where[id_][0]["id_galaxy"] for id_ in lit["albums"] if id_ in where})}
    is_growing = until is not None and not (galaxy or missed or id_release or name)
    picture = _opened(shown, whole["missed"].get(shown["id_galaxy"], [])) if shown and not is_growing else whole
    steps = whole["growth"]["steps"] if whole["growth"] and is_growing else []
    return {
        "picture": picture,
        "galaxy": galaxy,
        "card": _card(file_db, whole["records"], id_release, where.get(id_release)) if id_release else None,
        "missed": missed,
        "has_missed": any(part.get("open") for part in picture["galaxies"]),
        "artist": name,
        "lit": lit,
        "step": min(steps, key=lambda step: abs(step["number"] - until), default=None),
        "counts": [sum(star["id_release"] in lit["albums"] for star in part["stars"]) if lit else 0 for part in picture["galaxies"]],
    }


def _opened(galaxy: dict, missed: list) -> dict:
    """Draws a galaxy as a universe of its groups, with the missed albums that belong in each."""
    groups = [
        group | {"id_galaxy": number, "groups": [group | {"missed": [one for one in missed if one["id_group"] == group["id_group"]]}], "name": ", ".join(group["styles"]) or "Other", "about": _about(group)}
        for number, group in enumerate(galaxy["groups"])
    ]
    return universe(groups, [], [], MANY, ZOOM, SPREAD)


def _about(group: dict) -> str:
    """The artists of a group and how many albums it has."""
    # The last space does not break, or the number could be on a line by itself
    return (", ".join(group["artists"]) + " ·\N{NO-BREAK SPACE}" if group["artists"] else "") + f"{group['qty']:,}"


def _card(file_db: str, records: dict, id_release: int, place: tuple | None) -> dict:
    """An album, with what is `close` to it, whether you can leave from it in the explorer (`can_fly`) and, for one that has little in common with the others, `why`."""
    record = records[id_release]
    why = None
    if place is None:
        why = "It fits in no galaxy: it has too little in common with your other albums."
    elif place[2]:
        why = "An outsider: it has little in common with the others here."
    if why and not record["styles"]:
        why += " Discogs has no style for it, which is nearly always the reason."
    return record | {"why": why, "close": Release(id_release=id_release, file_db=file_db).close(records), "can_fly": Stars(file_db).of_record(id_release) is not None}
