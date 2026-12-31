"""The band families: artists who belong together, as members went from one to another."""

from app_explorer.discogs_extractor.family_map import person_box, short
from app_explorer.discogs_extractor.same_artist import one_of

from .people import People

# A family is called after so many of its artists
QTY_NAMES = 2
# So many covers of each on the page with all of them, and of each artist next to the map
QTY_COVERS, QTY_CARD = 8, 6


class Families(People):
    """Reads the families that a load found."""

    def are_there(self) -> bool:
        """Whether there is a family. A small collection can have none, and neither has a database from before a load looked for them."""
        return self.table_exists("family") and not self.read_sql("SELECT 1 FROM family LIMIT 1").is_empty()

    def all(self) -> list:
        """The families, those with the most albums first.

        Returns:
            list: Each with its `id_family`, `qty_albums`, the `names` it is called after, the names of all its
                `artists` and of the `people` who tie them, and its first `covers`: a record of each artist.
        """
        if not self.are_there():
            return []
        found = self.read_sql("SELECT * FROM family ORDER BY qty_albums DESC, id_family").to_dicts()
        artists, people = self._rows("family_artist"), self._rows("family_person")
        records = self._records({row["releases"][0] for rows in artists.values() for row in rows})
        for family in found:
            theirs = artists[family["id_family"]]
            family["artists"] = [row["name_artist"] for row in theirs]
            family["names"] = family["artists"][:QTY_NAMES]
            family["people"] = [row["name_artist"] for row in people[family["id_family"]]]
            first = dict.fromkeys(row["releases"][0] for row in theirs)
            family["covers"] = [records[id_] for id_ in first if id_ in records][:QTY_COVERS]
        return found

    def id_of(self, id_artist: int) -> int | None:
        """The family that an artist is in, under any of their names, None for who is in none. An artist is in one at most."""
        if not self.table_exists("family_artist"):
            return None
        rows = self.read_sql("SELECT id_family FROM family_artist WHERE id_artist = :id", id=one_of(self, id_artist)).rows()
        return rows[0][0] if rows else None

    def family(self, id_family: int, who: int | None = None) -> dict | None:
        """A family as a map, with one of them chosen.

        Args:
            id_family (int): The family: the id of its first artist.
            who (int | None): Who is chosen. Without one, or when they are not in it, the first who ties others.

        Returns:
            dict | None: The `names` it is called after, `qty_albums`, the `width` and `height` of the map, its
                `points`, its `lines`, who is `chosen`, and the `people` who tie others. A point is an artist or a
                person, as `_point` gives them, with whether it `is_lit`: chosen, or tied to who is. A line has where
                it goes and whether it `is_lit`. None when there is no such family.
        """
        if not self.are_there():
            return None
        rows = self.read_sql("SELECT * FROM family WHERE id_family = :id", id=id_family).to_dicts()
        if not rows:
            return None
        artists, people = (self._rows(name, id_family)[id_family] for name in ("family_artist", "family_person"))
        ties = self.read_sql("SELECT * FROM family_tie WHERE id_family = :id", id=id_family).to_dicts()
        records = self._records({id_ for row in (*artists, *ties) for id_ in row["releases"]})
        known, _ = self._known({row["id_artist"] for row in (*artists, *people)})
        points = {row["id_artist"]: self._point(row, known) | {"is_artist": True, "ties": [], "tied_by": []} for row in artists}
        for row in artists:
            points[row["id_artist"]]["records"] = [records[id_] for id_ in row["releases"] if id_ in records]
        for row in people:
            points.setdefault(row["id_artist"], self._point(row, known) | {"is_artist": False, "ties": [], "tied_by": []})
        for row in people:
            points[row["id_artist"]]["ties"] = theirs = []
            on = {tie["id_artist"]: tie["releases"] for tie in ties if tie["id_person"] == row["id_artist"]}
            for artist in artists:
                if artist["id_artist"] in on:
                    is_own = artist["id_artist"] == row["id_artist"]
                    albums = [records[id_] for id_ in on[artist["id_artist"]] if id_ in records]
                    theirs.append({"artist": points[artist["id_artist"]], "is_own": is_own, "records": albums})
                    if not is_own:
                        points[artist["id_artist"]]["tied_by"].append(points[row["id_artist"]])
        chosen = points.get(one_of(self, who)) or points[people[0]["id_artist"]]
        pairs = [(point, tie["artist"]) for point in points.values() for tie in point["ties"] if not tie["is_own"]]
        # Of an artist also who those people tie them to
        through = {chosen["id_artist"]} | ({person["id_artist"] for person in chosen["tied_by"]} if not chosen["ties"] else set())
        lines = [
            {"from": one, "to": other, "is_lit": one["id_artist"] in through or other["id_artist"] == chosen["id_artist"]}
            for one, other in pairs
        ]
        lit = {line[end]["id_artist"] for line in lines if line["is_lit"] for end in ("from", "to")} | through
        for point in points.values():
            point["is_lit"] = point["id_artist"] in lit
        return rows[0] | {
            "names": [row["name_artist"] for row in artists][:QTY_NAMES],
            "points": list(points.values()),
            "lines": lines,
            "chosen": chosen,
            "people": [points[row["id_artist"]] for row in people],
        }

    @staticmethod
    def _point(row: dict, known: dict) -> dict:
        """Who is on the map, and where.

        `x` and `y`, its name as it is there (`short`), how `wide` that is for a person, whether they have a page, and which.
        """
        who, name = known.get(row["id_artist"]), row["name_artist"] or ""
        return {
            "short": short(name), "wide": person_box(name)[0],
            "id_artist": row["id_artist"], "name_artist": row["name_artist"], "x": row["x"], "y": row["y"],
            "has_page": who is not None, "has_artist_page": bool(who and who["has_artist_page"]),
        }

    def _rows(self, name_table: str, id_family: int | None = None) -> dict:
        """The rows of a table per family, in their order."""
        only = "" if id_family is None else f"WHERE id_family = {int(id_family)}"
        found = {}
        for row in self.read_sql(f"SELECT * FROM {name_table} {only} ORDER BY id_family, place").to_dicts():
            found.setdefault(row["id_family"], []).append(row)
        return found
