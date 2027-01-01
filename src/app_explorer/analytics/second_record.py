"""The artists of whom the collection has one album, and which second one they deserve."""

import re
from collections import Counter

from app_explorer.discogs_extractor.albums import Albums
from app_explorer.missing import add_addresses, add_wanted, sql_missing, with_details
from app_explorer.names import plain_name
from db_operations import DBStorage

from .keep import keep
from .people import People

# How many artists the page shows at first, and how many at most
QTY_SECOND, MOST_SECOND = 10, 50
# An album with fewer tracks is a single or an EP
FEWEST_TRACKS = 5
# So many stars, or more, say that the owner likes a record
LIKED = 4
# So many people are named, and only those count for the order
QTY_PEOPLE = 3
# Discogs does not say which albums are a collection of old songs, so their titles have to
_COLLECTION = re.compile(
    r"\b(best of|greatest|greats|hits|collection|collected|anthology|essential|singles|compilation|box(ed)?( set)?|super club mix|remix(es|ed)?)\b", re.IGNORECASE,
)


class SecondRecord(DBStorage):
    """Reads of whom there is one album, and what they made besides."""

    def find(self) -> dict:
        """Who deserves a second record, those with the most reasons first.

        Returns:
            dict: The `artists`, each with `id_artist`, `name_artist`, the album there is (`have`), the one
                to look for (`album`), and why, in `reasons`: `wanted`, `liked`, `old_songs`, `person` and `known`.
                How many artists there are with one album (`qty`), and of how many of those no album has
                its details yet (`qty_unknown`).
        """
        albums = Albums(file_db=self.file_db)
        leaders = albums.leaders()
        on = Counter(leader for some in leaders.values() for leader in some)
        # Who has one album under all names, with the number of it
        one = {leader: number for number, some in leaders.items() for leader in some if on[leader] == 1}
        missed = self._missed(albums, one)
        have = self._have({number: albums.first[number] for number in one.values()})
        chosen, named = {}, set()
        for leader, album in missed:
            key = album["type"], album["id"]
            # An album by two of them is for the first, and the other gets the next one
            if leader not in chosen and key not in named and (album["is_wanted"] or album["is_album"]):
                chosen[leader] = album
                named.add(key)
        people = People(file_db=self.file_db).on_albums(
            {(album["type"], album["id"]): {album["id_artist"]} for album in chosen.values() if album["album"]}
        )
        artists = []
        for leader, album in chosen.items():
            album["people"] = [
                person for person in people.get((album["type"], album["id"]), [])
                if albums.one.get(person["id_artist"], person["id_artist"]) != leader
            ]
            mine = have[one[leader]]
            reasons = _reasons(album, mine)
            if reasons:
                name = albums.names.get(album["id_artist"]) or plain_name(album["name_artist"])
                artists.append({"id_artist": album["id_artist"], "name_artist": name, "have": mine, "album": album, "reasons": reasons})
        artists.sort(key=_order)
        known = {leader for leader, album in missed if album["album"]}
        return {"artists": artists[:MOST_SECOND], "qty": len(one), "qty_unknown": len(one.keys() - known)}

    def _missed(self, albums: Albums, one: dict) -> list:
        """What is missing of these artists.

        Returns:
            list: Per album who it counts for, and the album, with whether it `is_wanted`, and whether it
                `is_album`: no single, and no collection of old songs. What is on the wantlist first, and then
                what most people have.
        """
        sql = f"""
            {sql_missing(self)}, tracks AS (SELECT type, id_album, COUNT(*) AS qty FROM album_tracks GROUP BY type, id_album)
            SELECT m.*, COALESCE(NULLIF(album.url_cover, ''), m.url_thumb) AS url_cover, COALESCE(tracks.qty, 0) AS qty_tracks
            FROM missing m
            LEFT JOIN album ON album.type = m.type AND album.id_album = m.id AND album.is_known
            LEFT JOIN tracks ON tracks.type = m.type AND tracks.id_album = m.id
            WHERE album.id_album IS NOT NULL OR m.type = 'master'
            ORDER BY m.qty_has DESC, m.type, m.id, m.id_artist
        """
        rows = self.read_sql(sql).to_dicts() if self.table_exists("album_tracks") else []
        whose = albums.leaders({id_: {id_} for id_ in {row["id_artist"] for row in rows}})
        found = [(leader, dict(row)) for row in rows for leader in whose[row["id_artist"]] if leader in one]
        some = [row for _, row in found]
        add_addresses(some, with_details(self))
        add_wanted(some, self)
        for row in some:
            row["is_album"] = row["qty_tracks"] >= FEWEST_TRACKS and not is_old_songs(row["title"])
        return sorted(found, key=lambda pair: not pair[1]["is_wanted"])

    def _have(self, first: dict) -> dict:
        """The albums there are, by their number, each as the record that was added first.

        Args:
            first (dict): The release per album.
        """
        sql = f"""
            SELECT ci.id_release, MAX(ci.title) AS title, MAX(ci.url_thumbnail) AS url_thumb, MAX(ci.rating) AS rating, MAX(am.qty_has) AS qty_has
            FROM collection_items ci
            LEFT JOIN release r ON r.id_release = ci.id_release
            LEFT JOIN artist_masters am ON am.type = 'master' AND am.id_master = COALESCE(NULLIF(ci.id_master, 0), NULLIF(r.id_master, 0))
            WHERE ci.id_release IN ({", ".join(map(str, first.values())) or "NULL"})
            GROUP BY ci.id_release
        """
        rows = {row["id_release"]: row for row in self.read_sql(sql).to_dicts()}
        return {number: rows[id_release] for number, id_release in first.items()}


def is_old_songs(title: str | None) -> bool:
    """Whether an album is a collection of old songs, as far as its title says so."""
    return bool(_COLLECTION.search(title or ""))


def _reasons(album: dict, have: dict) -> list:
    """Why an album is the second to get, of an artist of whom there is one."""
    true = {
        "wanted": album["is_wanted"],
        "liked": (have["rating"] or 0) >= LIKED,
        "old_songs": is_old_songs(have["title"]),
        "person": album["people"],
        "known": have["qty_has"] and album["qty_has"] > have["qty_has"],
    }
    return [name for name, is_true in true.items() if is_true]


def _order(artist: dict) -> tuple:
    """The most reasons first, then who is on it of whom there are the most records, and what most people have."""
    album = artist["album"]
    on = sum(person["qty_others"] for person in album["people"][:QTY_PEOPLE])
    return -len(artist["reasons"]), -album["is_wanted"], -on, -album["qty_has"], album["type"], album["id"]


def second_record(file_db: str) -> dict:
    """Who deserves a second record, as `SecondRecord.find` gives it, kept as long as nothing changes."""
    return keep("second", file_db, lambda: SecondRecord(file_db=file_db).find())
