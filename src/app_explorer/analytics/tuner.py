"""The collection as a radio: a genre, and the styles in it as stations on a dial."""

import math
from collections import Counter, defaultdict

from app_explorer.missing import SQL_PRESSINGS
from app_explorer.names import NOBODY, name_without_page, plain_name
from db_operations import DBStorage

from .artists import SQL_ALBUMS, SQL_PICTURE
from .keep import keep

# On the dial, besides the station with all of the genre
STATIONS = 8
# Where the first and the last station are, in percent of the width. The last needs room for its name
FIRST, LAST = 4, 91
# So many styles are named as often heard with the one that is on
OFTEN_WITH = 2
# In the line-up at most, and at least, as the faces say the same when there are fewer
LINE_UP, LINE_UP_MIN = 13, 3
# The last place in the line-up of each size of name, the largest first
SIZES = (1, 4, 8, LINE_UP)


class Tuner(DBStorage):
    """Reads the collection as the tuner needs it: all of it at once, as a station can be any part."""

    def records(self) -> dict:
        """The albums in the collection, each once.

        Returns:
            dict: By the id of the pressing that was added first, in the order of the title: the
                `title` and the `titles` of all pressings, `url_cover`, the `year` of the music,
                `qty_pressings` and `qty_copies`, `genres` and `styles` as sets, and `artists`, those
                of all pressings. Those have an `id_artist`, a `name`, and `has_page`, which
                "Various" has not.
        """
        sql = f"""
            SELECT id_release, title, titles, year, COALESCE(url_cover, url_thumb) AS url_cover, qty_pressings, qty_copies
            FROM {SQL_ALBUMS}
        """
        rows = self.read_sql(sql).to_dicts()
        rows.sort(key=lambda row: (by_name(row["title"]), row["id_release"]))
        records = {
            row["id_release"]: row | {"genres": set(), "styles": set(), "artists": []} for row in rows
        }
        first = self.first_of()
        for table, column, key in (
            ("release_genres", "name_genre", "genres"), ("release_styles", "name_style", "styles")
        ):
            for id_release, name in self.read_sql(f"SELECT id_release, {column} FROM {table}").iter_rows():
                if id_release in first and name:
                    records[first[id_release]][key].add(name)
        sql = f"""
            SELECT DISTINCT pressing.id_first, ra.id_artist, a.name_artist FROM release_artists ra
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = ra.id_release
            LEFT JOIN artist a ON a.id_artist = ra.id_artist
            ORDER BY pressing.id_first, a.name_artist, ra.id_artist
        """
        for id_release, id_artist, name in self.read_sql(sql).iter_rows():
            has_page = bool(name) and id_artist not in NOBODY
            records[id_release]["artists"].append({
                "id_artist": id_artist,
                "name": plain_name(name) if has_page else name_without_page(id_artist),
                "has_page": has_page,
            })
        return records

    def first_of(self) -> dict:
        """For each record in the collection the pressing of its album that was added first."""
        return dict(self.read_sql(f"SELECT id_release, id_first FROM {SQL_PRESSINGS}").iter_rows())

    def by_pressing(self, records: dict) -> dict:
        """The albums by the id of each of their pressings.

        Args:
            records (dict): The albums, as `records` gives them.
        """
        return {id_release: records[id_first] for id_release, id_first in self.first_of().items()}

    def add_pictures(self, artists: list) -> None:
        """Adds `url_image` to artists, None for who has no picture.

        Args:
            artists (list): The artists, each with an `id_artist`.
        """
        ids = ", ".join(str(int(artist["id_artist"])) for artist in artists) or "NULL"
        pictures = dict(
            self.read_sql(f"SELECT id_artist, url_image FROM {SQL_PICTURE} WHERE id_artist IN ({ids})").iter_rows()
        )
        for artist in artists:
            artist["url_image"] = pictures.get(artist["id_artist"])


def by_name(name: str | None) -> str:
    """What to sort a title or name by: without the quotes and dots in front, or capitals."""
    return (name or "").lstrip(".'\"“‘… ").casefold()


def artists_of(records: dict) -> list:
    """The artists with a page on these records.

    Args:
        records (dict): The records, as `Tuner.records` gives them.

    Returns:
        list: Each once, those on the most of these records first, with that number in `qty`.
    """
    found = {}
    for record in records.values():
        for artist in record["artists"]:
            if artist["has_page"]:
                known = found.setdefault(artist["id_artist"], {**artist, "qty": 0})
                known["qty"] += 1
    return sorted(found.values(), key=lambda a: (-a["qty"], by_name(a["name"]), a["id_artist"]))


def tune(records: dict, genre: str | None = None, style: str | None = None, count_artists: bool = False) -> dict:
    """Finds the station.

    Args:
        records (dict): The records, as `Tuner.records` gives them.
        genre (str | None): The genre, None for everything. One that is not in the collection, such
            as in an old bookmark, counts as None.
        style (str | None): The style, None for all. One that is not in the genre counts as None.
        count_artists (bool): Whether the numbers of the genres and styles are of artists. What only
            has records without an artist to show is then left out.

    Returns:
        dict: What is on, in `genre`, `style` and `name`, and its `records`. For choosing another:
            the `genres`, the `stations` on the dial, the `before` and `after` of this one, and
            `more`, the smaller styles. About the station: `artists`, `first_year`, `last_year`
            and `often`, the styles that are heard with it the most.
    """
    if count_artists:
        records = {i: r for i, r in records.items() if any(a["has_page"] for a in r["artists"])}

    def size(some: dict) -> int:
        return len(artists_of(some)) if count_artists else len(some)

    in_genre, in_style = defaultdict(dict), defaultdict(dict)
    for id_release, record in records.items():
        for name in record["genres"]:
            in_genre[name][id_release] = record
    genre = genre if genre in in_genre else None
    heard = in_genre[genre] if genre else records
    for id_release, record in heard.items():
        for name in record["styles"]:
            in_style[name][id_release] = record
    style = style if style in in_style else None
    on = in_style[style] if style else heard
    styles = _largest_first(in_style)
    dial = styles[:STATIONS]
    if style and style not in dial:
        dial = [*dial, style]
    years = [record["year"] for record in on.values() if record["year"]]
    with_it = Counter(name for record in on.values() for name in record["styles"] if style and name != style)
    return {
        "genre": genre,
        "style": style,
        "name": station_name(genre, style),
        "records": on,
        "artists": artists_of(on),
        "first_year": min(years, default=None),
        "last_year": max(years, default=None),
        "often": sorted(with_it, key=lambda name: (-with_it[name], name.casefold()))[:OFTEN_WITH],
        "genres": [{"name": None, "qty": size(records)}]
        + [{"name": name, "qty": size(in_genre[name])} for name in _largest_first(in_genre)],
        "more": [{"name": name, "qty": size(in_style[name])} for name in styles[STATIONS:]],
        **_dial([None, *dial], style),
    }


def station_name(genre: str | None, style: str | None) -> str:
    """What a station is called: by its style, or by all of its genre."""
    return style or (f"All {genre}" if genre else "Everything")


def station_of(genre: str | None, style: str | None, genres: list, styles: list) -> dict | None:
    """The station that a record or an artist was chosen on, for a way back to it.

    Args:
        genre (str | None): The genre of the station, as the address says.
        style (str | None): Its style.
        genres (list): The names of the genres that the record or artist can have been on.
        styles (list): Those of the styles.

    Returns:
        dict | None: The `genre`, `style` and `name`, or None when it is on no such station.
    """
    if not (genre or style) or (genre and genre not in genres) or (style and style not in styles):
        return None
    return {"genre": genre or None, "style": style or None, "name": station_name(genre, style)}


def sounds_like(records: dict, id_release: int, qty: int, without: tuple = ()) -> list:
    """The records by others that share the most styles with one, and then those closest in year.

    Args:
        records (dict): The records, as `Tuner.records` gives them.
        id_release (int): The record.
        qty (int): How many at most.
        without (tuple): The ids of the records to leave out.

    Returns:
        list: The records. Empty for one that is not in the collection or has no style.
    """
    this = records.get(id_release)
    if this is None:
        return []
    by = {artist["id_artist"] for artist in this["artists"] if artist["has_page"]}
    found = [
        record
        for id_, record in records.items()
        if id_ not in (id_release, *without)
        and this["styles"] & record["styles"]
        and not by & {artist["id_artist"] for artist in record["artists"]}
    ]

    def alike(record: dict) -> tuple:
        years = this["year"], record["year"]
        return -len(this["styles"] & record["styles"]), abs(years[0] - years[1]) if all(years) else math.inf

    return sorted(found, key=alike)[:qty]


def _largest_first(groups: dict) -> list:
    return sorted(groups, key=lambda name: (-len(groups[name]), name.casefold()))


def _dial(names: list, on: str | None) -> dict:
    """Puts the stations on the dial, at a `place` in percent.

    On a phone there is only room for this one and those next to it: `side` says which that are.
    After the last comes the first.
    """
    at, qty = names.index(on), len(names)
    sides = {(at - 1) % qty: "before", (at + 1) % qty: "after", at: "on"}
    return {
        "stations": [
            {
                "name": name,
                "place": round(FIRST + (LAST - FIRST) * place / max(qty - 1, 1), 2),
                "side": sides.get(place),
            }
            for place, name in enumerate(names)
        ],
        # None is a station too: all of the genre
        "has_others": qty > 1,
        "before": names[(at - 1) % qty],
        "after": names[(at + 1) % qty],
    }


def line_up(artists: list) -> list:
    """The artists as on the poster of a festival.

    Args:
        artists (list): The artists, as `artists_of` gives them.

    Returns:
        list: The rows, each with a `size` from 1, the largest, to 4 and its `artists`. Artists with
            as many records are in the same row. Empty when there are too few.
    """
    if len(artists) < LINE_UP_MIN:
        return []
    shown = artists[:LINE_UP]
    last_place = {artist["qty"]: place for place, artist in enumerate(shown, start=1)}
    rows = {}
    for artist in shown:
        size = next(size for size, last in enumerate(SIZES, start=1) if last_place[artist["qty"]] <= last)
        rows.setdefault(size, []).append(artist)
    return [{"size": size, "artists": some} for size, some in rows.items()]


def records_of(file_db: str) -> dict:
    """The collection, as `Tuner.records` gives it. For who reads it only, as it is kept."""
    return keep("records", file_db, lambda: Tuner(file_db).records())
