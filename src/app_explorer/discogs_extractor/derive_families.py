"""Derives the band families of the collection: artists who belong together, as members went from one to another."""

from db_operations import DBStorage

from .albums import Albums
from .families import families
from .family_map import cover_box, person_box, places


class DeriveFamilies(DBStorage):
    """Derives the families, with who ties them, by which albums, and where everyone is on the map."""

    def __init__(self, file_db: str) -> None:
        """Initializes DeriveFamilies with database information.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Makes the tables family, family_artist, family_person and family_tie."""
        albums = Albums(file_db=self.file_db)
        years, names = albums.years(), albums.names
        by_leader = {}
        for album, leaders in albums.leaders().items():
            for artist in leaders:
                by_leader.setdefault(artist, set()).add(album)

        def releases(some: set) -> list:
            return [albums.first[album] for album in sorted(some, key=lambda a: (years.get(a) or 9999, a))]

        rows, artists, people, ties = [], [], [], []
        for one in families(albums.members_playing(), by_leader):
            # A family has the id of its first artist, so its address stays as long as they are
            id_family = one["artists"][0]
            # Who has albums of their own is on the map as an artist
            others = [person for person in one["people"] if person not in one["artists"]]
            number = {id_: i for i, id_ in enumerate([*one["artists"], *others])}
            boxes = [cover_box(names.get(a, "")) for a in one["artists"]] + [person_box(names.get(p, "")) for p in others]
            lines = {tuple(sorted((number[person], number[a]))) for person, by in one["people"].items() for a in by if a != person}
            spots, width, height = places(boxes, sorted(lines))
            rows.append((id_family, one["qty_albums"], width, height))
            artists += [
                (id_family, a, names.get(a), place, releases(by_leader[a]), *spots[number[a]]) for place, a in enumerate(one["artists"])
            ]
            people += [(id_family, p, names.get(p), place, *spots[number[p]]) for place, p in enumerate(one["people"])]
            ties += [(id_family, p, a, releases(on)) for p, by in one["people"].items() for a, on in by.items()]
        self.store_rows("family", {"id_family": "BIGINT", "qty_albums": "INT", "width": "DOUBLE", "height": "DOUBLE"}, rows)
        spot = {"x": "DOUBLE", "y": "DOUBLE"}
        columns = {"id_family": "BIGINT", "id_artist": "BIGINT", "name_artist": "VARCHAR", "place": "INT"}
        self.store_rows("family_artist", columns | {"releases": "BIGINT[]"} | spot, artists)
        self.store_rows("family_person", columns | spot, people)
        columns = {"id_family": "BIGINT", "id_person": "BIGINT", "id_artist": "BIGINT", "releases": "BIGINT[]"}
        self.store_rows("family_tie", columns, ties)
