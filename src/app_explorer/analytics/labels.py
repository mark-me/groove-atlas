"""The page of a label: its albums in the collection, who made them, and the labels near it."""

from collections import Counter

from app_explorer.missing import SQL_ALBUM, SQL_PRESSINGS
from app_explorer.names import NOBODY, is_label, plain_name
from app_explorer.roles import plays

from .label_names import SQL_NAMES, labels_of
from .people import QTY_RECORDS, People, _by_year, _mostly

# Of each part the first so many
QTY_MAKERS, QTY_PLAYERS, QTY_NEAR = 12, 8, 6
# Labels are near with so many artists on both, of whom so many are named
SHARED, QTY_NAMED = 2, 3


class Labels(People):
    """Reads the labels by the pressings in the collection: one that was reissued is with the label that did."""

    def named(self, text: str) -> list:
        """The labels with a text in their name.

        Args:
            text (str): The text.

        Returns:
            list: By name, each with its `id_label`, its `name` and its `qty_albums`.
        """
        found = [row for row in labels_of(self) if text.casefold() in row["name"].casefold()]
        return sorted(found, key=lambda row: (row["name"].casefold(), row["id_label"]))

    def label(self, id_label: int) -> dict | None:
        """A label with what the collection has of it.

        Args:
            id_label (int): The id of the label at Discogs.

        Returns:
            dict | None: Its `id_label` and `name`, its `albums` by the year of the music, each with the
                `catno` it has there or None, the `artists` those are by, a name per id, and their `first`
                and `last` year, None without one. With more than one album also its `makers`, its
                `players` and the labels that are `near`; with one these are empty. None for what has no
                record in the collection, or is no label.
        """
        albums, name = self._albums(id_label)
        if not albums or not is_label(id_label, name):
            return None
        years = [album["year"] for album in albums.values() if album["year"]]
        artists = {by["id_artist"]: by["name_artist"] for album in albums.values() for by in album["artists"]}
        artists = {id_: plain_name(artist) for id_, artist in artists.items() if id_ not in NOBODY}
        is_one = len(albums) == 1
        credits = [] if is_one else self._on_label(id_label)
        return {
            "id_label": id_label,
            "name": plain_name(name),
            "albums": sorted(albums.values(), key=_by_year),
            "artists": artists,
            "first": min(years, default=None),
            "last": max(years, default=None),
            "makers": self._makers(credits),
            "players": self._players(credits, albums),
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

    def _on_label(self, id_label: int) -> list:
        """Who is on the records of a label or made them, without those on their own albums."""
        of_label = "AND c.id_release IN (SELECT id_release FROM release_labels WHERE id_label = :id)"
        return [credit for credit in self._worked(of_label, id=id_label) if not credit["is_own"]]

    def _makers(self, credits: list) -> list:
        """Who made the sound and the look of the most albums, without playing on them.

        Returns:
            list: Those on the most first, each with `does` and `qty_records`.
        """
        found = [
            self._who(some[0]) | {"does": _mostly([{"roles": credit["does"]} for credit in some]), "qty_records": len(some)}
            for some in _by_person(credit for credit in credits if credit["is_made"])
        ]
        return _most_first(found)[:QTY_MAKERS]

    def _players(self, credits: list, albums: dict) -> list:
        """Who plays on the most albums by others, those on the most first, with their `roles` and those albums in `others`."""
        found = [
            self._who(some[0]) | {
                "roles": _mostly([{"roles": [role for role in credit["roles"] if plays(role)]} for credit in some]),
                "qty_records": len(some),
                "others": sorted((albums[credit["id_release"]] for credit in some), key=_by_year),
            }
            for some in _by_person(credit for credit in credits if not credit["is_made"])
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


def _by_person(credits) -> list:
    """The credits of each person who has several."""
    found = {}
    for credit in credits:
        found.setdefault(credit["id_artist"], []).append(credit)
    return [some for some in found.values() if len(some) >= QTY_RECORDS]


def _most_first(people: list) -> list:
    return sorted(people, key=lambda p: (-p["qty_records"], p["name_artist"].casefold(), p["id_artist"]))
