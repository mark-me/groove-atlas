"""The queries behind the Connections page."""

from dataclasses import dataclass, field

import igraph as ig

from db_operations import DBStorage

# The kinds of tie, the closest first: a line is drawn as its closest one
TIES = {
    "name": "Other name",
    "member": "Member",
    "together": "Together on a record",
    "credit": "On the record",
}


@dataclass
class Link:
    """What ties two artists.

    Attributes:
        one: The lower id of the two.
        other: The higher id.
        ties: The kinds of tie, the closest first.
        records: The records that show it, as dictionaries with the id, the title, and who did what.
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
        self.artists, self.communities, self.links = {}, [], []
        # A database from before there was a network has none of its tables
        if self.table_exists("artist_community"):
            self._read()

    def _read(self) -> None:
        sql = """
            SELECT v.*, img.url_image, img.url_image_150
            FROM artist_vertex v
            LEFT JOIN (
                SELECT id_artist, MIN(url_image) AS url_image, MIN(url_image_150) AS url_image_150
                FROM artist_images WHERE type = 'primary' GROUP BY id_artist
            ) img ON img.id_artist = v.id_artist
            ORDER BY v.id_artist
        """
        self.artists = {row["id_artist"]: row for row in self.read_sql(sql).to_dicts()}
        self.communities = self.read_table("artist_community").sort("id_community").to_dicts()
        sql = """
            SELECT e.*, r.title
            FROM artist_edge e
            LEFT JOIN release r ON r.id_release = e.id_release
            ORDER BY r.year, r.title, e.detail
        """
        links = {}
        for row in self.read_sql(sql).to_dicts():
            pair = (row["id_artist_from"], row["id_artist_to"])
            link = links.setdefault(pair, Link(*pair))
            if row["relation_type"] not in link.ties:
                link.ties.append(row["relation_type"])
            if row["id_release"]:
                record = {key: row[key] for key in ("id_release", "title", "detail")}
                link.records.append(record | {"tie": row["relation_type"]})
        for link in links.values():
            link.ties.sort(key=list(TIES).index)
        self.links = [links[pair] for pair in sorted(links)]

    def for_drawing(self) -> dict:
        """The network as the script that draws it needs it.

        Returns:
            dict: The artists, communities and links.
        """
        return {
            "artists": [
                {
                    "id": a["id_artist"],
                    "name": a["name_artist"],
                    "records": a["qty_collection_items"],
                    "owned": bool(a["in_collection"]),
                    "community": a["id_community"],
                    "x": a["x"],
                    "y": a["y"],
                    "picture": a["url_image_150"] or a["url_image"] or None,
                }
                for a in self.artists.values()
            ],
            "communities": [
                {"id": c["id_community"], "name": c["name_community"]} for c in self.communities
            ],
            "links": [
                {"one": x.one, "other": x.other, "ties": x.ties, "records": x.records}
                for x in self.links
            ],
        }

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
                pair[0]["name_artist"].casefold(),
            ),
        )

    def way(self, id_from: int, id_to: int, ties: set) -> list:
        """The shortest way from one artist to another.

        Args:
            id_from (int): The artist to start from.
            id_to (int): The artist to reach.
            ties (set): The kinds of tie to go along.

        Returns:
            list: Each artist on the way with the link that leads to it, None for the first; empty
                when there is no way.
        """
        ids = list(self.artists)
        index = {id_artist: i for i, id_artist in enumerate(ids)}
        links = self._along(ties)
        graph = ig.Graph(n=len(ids), edges=[(index[x.one], index[x.other]) for x in links])
        if index[id_to] not in graph.subcomponent(index[id_from]):
            return []
        steps = graph.get_shortest_paths(index[id_from], to=index[id_to], output="epath")[0]
        way = [(self.artists[id_from], None)]
        for step in steps:
            way.append((self.artists[links[step].end(way[-1][0]["id_artist"])], links[step]))
        return way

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
