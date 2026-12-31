"""The queries behind the Connections page."""

import random
from collections import Counter
from dataclasses import dataclass, field

from app_explorer.missing import SQL_ALBUM
from db_operations import DBStorage

from .artists import SQL_ALBUMS, SQL_PICTURE
from .ring import Size, behind, on_ring
from .way import find_way

# The kinds of tie, the closest first: a line is drawn as its closest one
TIES = {
    "name": "Other name",
    "member": "Member",
    "together": "Together on a record",
    "credit": "On the record",
}
# These are there without a record that shows them
WITHOUT_RECORD = ("name", "member")
# How many ties someone has at least to be worth a start, and how many of the best are offered as one
WELL_CONNECTED = 3
QTY_STARTS = 5
# Of who comes next, behind the ring
QTY_NEXT = 12


@dataclass
class Link:
    """What ties two artists.

    Attributes:
        one: The lower id of the two.
        other: The higher id.
        ties: The kinds of tie, the closest first.
        records: The albums that show it, as dictionaries with the id, the title, and who did what.
    """

    one: int
    other: int
    ties: list = field(default_factory=list)
    records: list = field(default_factory=list)

    def end(self, id_artist: int) -> int:
        """The artist at the other end of the link."""
        return self.other if id_artist == self.one else self.one


class Network(DBStorage):
    """The network of artists that a load has derived."""

    def __init__(self, file_db, schema="main"):
        """Reads the network.

        Args:
            file_db: Path to the database file.
            schema (str, optional): The database schema to use. Defaults to "main".
        """
        super().__init__(file_db, schema)
        self.artists, self.links = {}, []
        # A database from before there was a network has none of its tables
        if self.table_exists("artist_edge"):
            self._read()

    def _read(self) -> None:
        sql = f"""
            SELECT v.*, img.url_image, img.url_image_150
            FROM artist_vertex v
            LEFT JOIN {SQL_PICTURE} img ON img.id_artist = v.id_artist
            ORDER BY v.id_artist
        """
        self.artists = {row["id_artist"]: row for row in self.read_sql(sql).to_dicts()}
        # A load counts the records of each artist, and the page says how many albums those are
        sql = f"""
            SELECT ra.id_artist, COUNT(DISTINCT one.id_album) FROM release_artists ra
            INNER JOIN {SQL_ALBUM} one ON one.id_release = ra.id_release GROUP BY ra.id_artist
        """
        qty_albums = dict(self.read_sql(sql).iter_rows())
        for artist in self.artists.values():
            artist["picture"] = artist["url_image_150"] or artist["url_image"] or None
            artist["qty_albums"] = qty_albums.get(artist["id_artist"], 0)
        # Who is on two pressings of an album has a tie by each, which show the same album
        sql = f"""
            SELECT e.id_artist_from, e.id_artist_to, e.relation_type, e.detail,
                album.id_release, album.id_album, album.title, album.url_cover
            FROM artist_edge e
            LEFT JOIN {SQL_ALBUM} one ON one.id_release = e.id_release
            LEFT JOIN {SQL_ALBUMS} album ON album.id_album = one.id_album
            ORDER BY album.year, album.title, album.id_release, e.detail
        """
        links = {}
        for row in self.read_sql(sql).to_dicts():
            pair = (row["id_artist_from"], row["id_artist_to"])
            link = links.setdefault(pair, Link(*pair))
            if row["relation_type"] not in link.ties:
                link.ties.append(row["relation_type"])
            if row["id_release"]:
                record = {key: row[key] for key in ("id_release", "id_album", "title", "url_cover", "detail")}
                _add(link.records, record | {"tie": row["relation_type"]})
        for link in links.values():
            link.ties.sort(key=list(TIES).index)
        self.links = [links[pair] for pair in sorted(links)]
        tied = {id_artist for pair in links for id_artist in pair}
        for id_artist, artist in self.artists.items():
            artist["is_tied"] = id_artist in tied

    def find(self, text: str) -> list:
        """The artists with a name like this.

        Args:
            text (str): The name, or words of it.

        Returns:
            list: The artists called exactly that; otherwise those with every word in their name.
        """
        text = text.strip().casefold()
        if not text:
            return []
        names = [(a["name_artist"].casefold(), a) for a in self.artists.values()]
        found = [a for name, a in names if name == text]
        found = found or [a for name, a in names if all(word in name for word in text.split())]
        return sorted(found, key=lambda a: a["name_artist"].casefold())

    def around(self, id_artist: int, ties: set) -> list:
        """The artists tied to this one.

        Args:
            id_artist (int): The artist.
            ties (set): The kinds of tie that count.

        Returns:
            list: Each artist with its link, the closest first.
        """
        found = [
            (self.artists[link.end(id_artist)], link)
            for link in self._along(ties)
            if id_artist in (link.one, link.other)
        ]
        order = list(TIES)
        return sorted(
            found,
            key=lambda pair: (
                order.index(pair[1].ties[0]),
                -len(pair[1].records),
                -pair[0]["qty_albums"],
                pair[0]["name_artist"].casefold(),
                pair[0]["id_artist"],
            ),
        )

    def best_connected(self) -> list:
        """The artists with a tie, those with the most ties first, then by name.

        Returns:
            list: Those in the collection, each with `qty_ties`, whatever the kind. Only in a network
                with none of them, the others.
        """
        qty = Counter(id_artist for link in self.links for id_artist in (link.one, link.other))
        found = [self.artists[id_artist] | {"qty_ties": qty[id_artist]} for id_artist in qty]
        found = [artist for artist in found if artist["in_collection"]] or found
        return sorted(found, key=lambda a: (-a["qty_ties"], a["name_artist"].casefold(), a["id_artist"]))

    def another(self, not_this: int | None) -> dict | None:
        """One of the well connected artists, at random.

        Args:
            not_this (int | None): The artist to pass over.

        Returns:
            dict | None: The artist, or None when there is no other.
        """
        found = [a for a in self.best_connected() if a["qty_ties"] >= WELL_CONNECTED and a["id_artist"] != not_this]
        return random.choice(found) if found else None

    def picture(self, id_artist: int, around: list, ties: set, size: Size) -> dict:
        """The network around an artist, with a place for everyone who is shown.

        Args:
            id_artist (int): The artist in the middle.
            around (list): Who they are tied to, as `around` gives them.
            ties (set): The kinds of tie that count.
            size (Size): For which screen.

        Returns:
            dict: The `size`, who is on the `ring` and who comes `next`, each an artist with an `x`
                and `y` from the middle, and the `lines`: from and to where, the closest `tie`, and
                whether it `is_near`, so one to the middle.
        """
        shown = around[: size.most]
        places = dict(zip((artist["id_artist"] for artist, _ in shown), on_ring(len(shown), size), strict=True))
        lines = [(places[artist["id_artist"]], (0, 0), link.ties[0], True) for artist, link in shown]
        tied = {id_artist, *(artist["id_artist"] for artist, _ in around)}
        further = {}
        for link in self._along(ties):
            ends = {link.one, link.other}
            if ends <= places.keys():
                lines.append((places[link.one], places[link.other], link.ties[0], False))
            elif len(ends & places.keys()) == 1 and not ends - places.keys() & tied:
                (other,), (near,) = ends - places.keys(), ends & places.keys()
                further.setdefault(other, []).append((places[near], link.ties[0]))
        chosen = sorted(
            further,
            key=lambda id_: (-len(further[id_]), -self.artists[id_]["qty_albums"], id_),
        )[:QTY_NEXT]
        spots = behind([[place for place, _ in further[id_]] for id_ in chosen], list(places.values()), size)
        found = {id_: spot for id_, spot in zip(chosen, spots, strict=True) if spot}
        lines += [(spot, place, tie, False) for id_, spot in found.items() for place, tie in further[id_]]
        return {
            "size": size,
            "ring": [self._at(id_, place) for id_, place in places.items()],
            "next": [self._at(id_, place) for id_, place in found.items()],
            "lines": [
                {"from": one, "to": other, "tie": tie, "is_near": is_near}
                for one, other, tie, is_near in sorted(lines, key=lambda line: line[3])
            ],
        }

    def _at(self, id_artist: int, place: tuple) -> dict:
        return self.artists[id_artist] | {"x": place[0], "y": place[1]}

    def way(self, id_from: int, id_to: int, ties: set) -> list:
        """The shortest way from one artist to another, along ties and albums.

        Args:
            id_from (int): The artist to start from.
            id_to (int): The artist to reach.
            ties (set): The kinds of tie to go along.

        Returns:
            list: Each `artist` on the way with what leads to it: the `ties` without a record, or
                the `album` both are on and the `parts` they had in it. Empty when there is no way.
        """
        edges, albums = [], {}
        for link in self._along(ties):
            pair = (link.one, link.other)
            edges += [(*pair, tie, None, None) for tie in link.ties if tie in WITHOUT_RECORD]
            for record in link.records:
                edges.append((*pair, record["tie"], record["id_album"], record["detail"]))
                albums.setdefault(record["id_album"], record)
        names = {id_artist: artist["name_artist"] for id_artist, artist in self.artists.items()}
        steps = find_way(edges, names, id_from, id_to)
        if steps is None:
            return []
        return [{"artist": self.artists[id_from], "ties": [], "album": None, "parts": []}] + [
            {
                "artist": self.artists[step.id_artist],
                "ties": step.ties,
                "album": albums.get(step.id_album),
                "parts": step.parts,
            }
            for step in steps
        ]

    def _along(self, ties: set) -> list:
        """The links with these kinds of tie, showing only those."""
        return [
            Link(
                link.one,
                link.other,
                [tie for tie in link.ties if tie in ties],
                [record for record in link.records if record["tie"] in ties],
            )
            for link in self.links
            if ties & set(link.ties)
        ]


def _add(records: list, record: dict) -> None:
    """Adds an album to those of a tie, or what someone did on another pressing to the one that is there."""
    who, _, roles = (record["detail"] or "").partition(": ")
    for known in records:
        if (known["id_album"], known["tie"]) != (record["id_album"], record["tie"]):
            continue
        known_who, _, known_roles = (known["detail"] or "").partition(": ")
        if known_who == who:
            if roles:
                known["detail"] = f"{who}: {', '.join(dict.fromkeys(known_roles.split(', ') + roles.split(', ')))}"
            return
    records.append(record)
