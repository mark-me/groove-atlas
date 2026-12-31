"""The page of a label: its albums in the collection, who made them, and the labels near it."""

from collections import Counter

from app_explorer.missing import SQL_ALBUM, SQL_PRESSINGS
from app_explorer.names import NOBODY, is_label, plain_name
from app_explorer.roles import made, on_the_record, plays

from .people import QTY_RECORDS, People, _by_year, _mostly

# Of each part the first so many
QTY_MAKERS, QTY_PLAYERS, QTY_NEAR = 12, 8, 6
# Labels are near with so many artists on both, of whom so many are named
SHARED, QTY_NAMED = 2, 3

# What a label is called. Discogs can have it in more than one way, such as "DOL" and "Dol": then the most common
SQL_NAMES = """(
    SELECT id_label, name_label FROM release_labels GROUP BY id_label, name_label
    QUALIFY ROW_NUMBER() OVER (PARTITION BY id_label ORDER BY COUNT(*) DESC, name_label) = 1
)"""


class Labels(People):
    """Reads the labels by the pressings in the collection: one that was reissued is with the label that did."""

    def named(self, text: str) -> list:
        """The labels with a text in their name.

        Args:
            text (str): The text.

        Returns:
            list: By name, each with its `id_label`, its `name` and its `qty_albums`.
        """
        sql = f"""
            SELECT rl.id_label, name.name_label AS name, COUNT(DISTINCT album.id_album) AS qty_albums
            FROM release_labels rl
            INNER JOIN {SQL_ALBUM} album ON album.id_release = rl.id_release
            INNER JOIN {SQL_NAMES} name ON name.id_label = rl.id_label
            GROUP BY rl.id_label, name.name_label
        """
        found = [row | {"name": plain_name(row["name"])} for row in self.read_sql(sql).to_dicts() if is_label(row["id_label"], row["name"])]
        found = [row for row in found if text.casefold() in row["name"].casefold()]
        return sorted(found, key=lambda row: (row["name"].casefold(), row["id_label"]))

    def label(self, id_label: int) -> dict | None:
        """A label with what the collection has of it.

        Args:
            id_label (int): The id of the label at Discogs.

        Returns:
            dict | None: Its `id_label` and `name`, its `albums` by the year of the music, each with the
                `catno` it has there or None, how many artists those are by (`qty_artists`), and their `first`
                and `last` year, None without one. With more than one album also its `makers`, its
                `players` and the labels that are `near`; with one these are empty. None for what has no
                record in the collection, or is no label.
        """
        albums, name = self._albums(id_label)
        if not albums or not is_label(id_label, name):
            return None
        years = [album["year"] for album in albums.values() if album["year"]]
        artists = {by["id_artist"] for album in albums.values() for by in album["artists"]} - set(NOBODY)
        is_one = len(albums) == 1
        return {
            "id_label": id_label,
            "name": plain_name(name),
            "albums": sorted(albums.values(), key=_by_year),
            "qty_artists": len(artists),
            "first": min(years, default=None),
            "last": max(years, default=None),
            "makers": [] if is_one else self._makers(id_label),
            "players": [] if is_one else self._players(id_label, albums),
            "near": [] if is_one else self._near(id_label),
        }

    def _albums(self, id_label: int) -> tuple[dict, str | None]:
        """The albums of a label by the pressing that was added first, and the name of the label.

        That pressing can be on another label. What is shown is the first one on this label.
        """
        sql = f"""
            SELECT pressing.id_first, rl.id_release, name.name_label, rl.catno, ci.title,
                NULLIF(ci.url_cover, '') AS url_cover, NULLIF(ci.url_thumbnail, '') AS url_thumb
            FROM release_labels rl
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = rl.id_release
            INNER JOIN collection_items ci ON ci.id_release = rl.id_release
            INNER JOIN {SQL_NAMES} name ON name.id_label = rl.id_label
            WHERE rl.id_label = :id
            ORDER BY ci.date_added NULLS LAST, rl.id_release, rl.rowid
        """
        rows = self.read_sql(sql, id=id_label).to_dicts()
        records = self._records({row["id_first"] for row in rows})
        albums = {}
        for row in rows:
            if row["id_first"] in albums:
                continue
            album = albums[row["id_first"]] = records[row["id_first"]] | {"id_release": row["id_release"], "title": row["title"]}
            # Discogs writes "none" for a record without a number. Of several, such as one per side, the first says enough
            album["catno"] = row["catno"] if (row["catno"] or "none").casefold() != "none" else None
            if row["url_cover"] or row["url_thumb"]:
                album |= {"url_cover": row["url_cover"], "url_thumb": row["url_thumb"]}
        return albums, rows[0]["name_label"] if rows else None

    def _on_label(self, id_label: int, counting) -> dict:
        """Who did something on several albums of a label that are not their own: per id the credits."""
        found = {}
        of_label = "AND c.id_release IN (SELECT id_release FROM release_labels WHERE id_label = :id)"
        for credit in self._credits(of_label, counting=counting, id=id_label):
            if not credit["is_own"]:
                found.setdefault(credit["id_artist"], []).append(credit)
        return found

    def _makers(self, id_label: int) -> list:
        """Who made the sound and the look of the most albums, without playing on them.

        Returns:
            list: Those on the most first, each with `does`, `qty_records` and `has_page`: who only did this has none.
        """
        plays_on = {(id_, credit["id_release"]) for id_, credits in self._on_label(id_label, _playing).items() for credit in credits}
        found = []
        for id_artist, credits in self._on_label(id_label, made).items():
            credits = [credit for credit in credits if (id_artist, credit["id_release"]) not in plays_on]
            if len(credits) >= QTY_RECORDS:
                found.append(self._who(credits[0]) | {"does": _mostly(credits), "qty_records": len(credits)})
        found = _most_first(found)[:QTY_MAKERS]
        known, _ = self._known([person["id_artist"] for person in found])
        for person in found:
            person["has_page"] = person["id_artist"] in known
        return found

    def _players(self, id_label: int, albums: dict) -> list:
        """Who plays on the most albums by others, those on the most first, with their `roles` and those albums in `others`."""
        found = [
            self._who(credits[0]) | {
                "roles": _mostly(credits), "qty_records": len(credits),
                "others": sorted((albums[credit["id_release"]] for credit in credits), key=_by_year),
            }
            for credits in self._on_label(id_label, _playing).values() if len(credits) >= QTY_RECORDS
        ]  # fmt: skip
        found = _most_first(found)[:QTY_PLAYERS]
        self._add_pictures(found)
        return found

    def _near(self, id_label: int) -> list:
        """The labels that share the most artists with this one.

        Two labels are often on the same record, and then share its artist without any more to it. So an
        artist counts who has an album on one of them that is not on the other.

        Returns:
            list: Those with the most first, each with its `id_label`, its `name`, `qty_artists`, and the
                names of the `artists` with the most albums on the two.
        """
        sql = f"""
            WITH one AS MATERIALIZED (
                SELECT DISTINCT rl.id_label, ra.id_artist, album.id_album FROM release_labels rl
                INNER JOIN release_artists ra ON ra.id_release = rl.id_release
                INNER JOIN {SQL_ALBUM} album ON album.id_release = rl.id_release
                WHERE ra.id_artist NOT IN {NOBODY}
            )
            SELECT one.id_label, one.id_artist, one.id_album, a.name_artist FROM one
            INNER JOIN artist a ON a.id_artist = one.id_artist
            WHERE one.id_artist IN (SELECT id_artist FROM one WHERE id_label = :id)
        """
        albums, names = {}, {}
        for id_, id_artist, id_album, name in self.read_sql(sql, id=id_label).iter_rows():
            albums.setdefault(id_, {}).setdefault(id_artist, set()).add(id_album)
            names[id_artist] = plain_name(name)
        here = albums.pop(id_label, {})
        labels = {row["id_label"]: row for row in self.named("")}
        found = []
        for id_, there in albums.items():
            shared = Counter({id_artist: len(some | here[id_artist]) for id_artist, some in there.items() if some != here[id_artist]})
            if id_ in labels and len(shared) >= SHARED:
                most = sorted(shared, key=lambda id_artist: (-shared[id_artist], names[id_artist].casefold()))
                found.append(labels[id_] | {"qty_artists": len(shared), "artists": [names[id_artist] for id_artist in most[:QTY_NAMED]]})
        return sorted(found, key=lambda one: (-one["qty_artists"], one["name"].casefold(), one["id_label"]))[:QTY_NEAR]


def _playing(role: str) -> tuple[str, ...]:
    """The parts of a role for who plays or sings."""
    return tuple(part for part in on_the_record(role) if plays(part))


def _most_first(people: list) -> list:
    return sorted(people, key=lambda p: (-p["qty_records"], p["name_artist"].casefold(), p["id_artist"]))
