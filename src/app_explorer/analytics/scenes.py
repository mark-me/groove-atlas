"""The scenes: people who kept playing together, on records by several artists."""

from collections import Counter

from app_explorer.discogs_extractor.same_artist import names_of, one_of
from app_explorer.missing import SQL_ALBUM
from app_explorer.names import NOBODY, plain_name

from .people import People
from .tape import TRACKS, tape

# A scene is called after so many of its people, and says so many artists that it plays with
QTY_NAMES, QTY_ARTISTS = 3, 5
# So many covers of each on the page with all of them
QTY_COVERS = 8


class Scenes(People):
    """Reads the scenes that a load found."""

    def are_there(self) -> bool:
        """Whether there is a scene. A small collection often has none, and a database from before a load looked for them neither."""
        return self.table_exists("scene") and not self.read_sql("SELECT 1 FROM scene LIMIT 1").is_empty()

    def all(self) -> list:
        """The scenes, those with the most albums first.

        Returns:
            list: Each with its `id_scene`, the `names` it is called after, `qty_people`, `qty_albums`,
                `year_from` and `year_to`, the names of the `artists` it plays with, those on the most albums
                first, and its first `covers`: records.
        """
        if not self.are_there():
            return []
        found = self.read_sql("SELECT * FROM scene ORDER BY qty_albums DESC, id_scene").to_dicts()
        people, albums = self._rows("scene_person"), self._rows("scene_album")
        known, _ = self._known({row["id_artist"] for rows in people.values() for row in rows})
        records = self._records({row["id_release"] for rows in albums.values() for row in rows})
        for scene in found:
            of_scene = [records[row["id_release"]] for row in albums[scene["id_scene"]] if row["id_release"] in records]
            theirs = people[scene["id_scene"]]
            scene["names"] = _names(theirs, known)
            scene["qty_people"] = sum(row["id_artist"] in known for row in theirs)
            scene["artists"] = _artists(of_scene)
            scene["covers"] = of_scene[:QTY_COVERS]
        return found

    def id_of(self, id_artist: int) -> int | None:
        """The scene that someone is in, under any of their names, None for who is in none. Nobody is in more than one."""
        if not self.table_exists("scene_person"):
            return None
        rows = self.read_sql("SELECT id_scene FROM scene_person WHERE id_artist = :id", id=one_of(self, id_artist)).rows()
        return rows[0][0] if rows else None

    def of_person(self, id_artist: int) -> list:
        """The scene that someone is in, as `_links` gives it: one or none."""
        id_scene = self.id_of(id_artist)
        return [] if id_scene is None else self._links([id_scene])

    def of_record(self, id_release: int) -> list:
        """The scenes that a record is in, also when another pressing is the one on their page, as `_links` gives them."""
        if not self.table_exists("scene_album"):
            return []
        sql = f"""
            SELECT DISTINCT s.id_scene FROM scene_album s
            INNER JOIN {SQL_ALBUM} one ON one.id_release = s.id_release
            INNER JOIN {SQL_ALBUM} other ON other.id_album = one.id_album
            WHERE other.id_release = :id
        """
        return self._links([id_scene for (id_scene,) in self.read_sql(sql, id=id_release).rows()])

    def _links(self, ids: list) -> list:
        """What a link to each of these scenes says: `id_scene`, the `names`, `year_from` and `year_to`, the largest first."""
        if not ids:
            return []
        some = ", ".join(map(str, ids))
        found = self.read_sql(f"SELECT * FROM scene WHERE id_scene IN ({some}) ORDER BY qty_albums DESC, id_scene").to_dicts()
        people = {id_scene: self._rows("scene_person", id_scene)[id_scene] for id_scene in ids}
        known, _ = self._known({row["id_artist"] for rows in people.values() for row in rows})
        return [scene | {"names": _names(people[scene["id_scene"]], known)} for scene in found]

    def scene(self, id_scene: int) -> dict | None:
        """A scene with its people and records.

        Args:
            id_scene (int): The scene: the id of its first person.

        Returns:
            dict | None: As `all` gives it, without the `covers`, and with its `people`, those on the most of
                its albums first, each with their picture, `qty_records` and the `roles` they have on most, its
                `records` by year, each with `who` of the scene is on it, and the first of its people on a
                `tape`. None when there is no such scene.
        """
        scene = next((one for one in self.all() if one["id_scene"] == id_scene), None)
        if scene is None:
            return None
        rows = self._rows("scene_album", id_scene)[id_scene]
        records = self._records({row["id_release"] for row in rows})
        rows = [row for row in rows if row["id_release"] in records]
        people = self._rows("scene_person", id_scene)[id_scene]
        known, _ = self._known({row["id_artist"] for row in people})
        roles = self._roles(records, set(known))
        found = []
        for row in people:
            if row["id_artist"] in known:
                credits = [
                    {"id_release": one["id_release"], "roles": roles[row["id_artist"], one["id_release"]]}
                    for one in rows if row["id_artist"] in one["people"]
                ]
                often = Counter(role for credit in credits for role in credit["roles"])
                found.append(known[row["id_artist"]] | {
                    "qty_records": len(credits), "roles": [role for role, _ in often.most_common(QTY_NAMES)], "credits": credits,
                })
        self._add_pictures(found)
        for row in rows:
            # The year that the scene goes by, that of the first pressing that is known
            records[row["id_release"]]["year"] = row["year"]
        on_tape = {
            id_: record | {"artists": [plain_name(by["name_artist"]) for by in record["artists"]]} for id_, record in records.items()
        }
        return scene | {
            "people": found,
            "records": [
                records[row["id_release"]] | {"who": [known[id_]["name_artist"] for id_ in row["people"] if id_ in known]} for row in rows
            ],
            "tape": tape(found[:TRACKS], on_tape),
        }

    def _roles(self, records: dict, ids: set) -> dict:
        """What each of these people does on each of these records, under any name, by the credits of all its pressings."""
        names = names_of(self, ids)
        releases, people = (", ".join(map(str, some)) or "NULL" for some in (records, names))
        sql = f"""
            SELECT other.id_release, one.id_release AS of_scene FROM {SQL_ALBUM} one
            INNER JOIN {SQL_ALBUM} other ON other.id_album = one.id_album
            WHERE one.id_release IN ({releases})
        """
        record_of = dict(self.read_sql(sql).rows())
        found = {}
        of_these = f"AND c.id_release IN ({', '.join(map(str, record_of)) or 'NULL'}) AND c.id_artist IN ({people})"
        for credit in self._credits(of_these, per_pressing=True):
            roles = found.setdefault((names[credit["id_artist"]], record_of[credit["id_release"]]), [])
            roles += [role for role in credit["roles"] if role not in roles]
        # Who a record is by does not need to have a credit on it
        return {(id_artist, id_): found.get((id_artist, id_), ["Artist"]) for id_artist in ids for id_ in records}

    def _rows(self, name_table: str, id_scene: int | None = None) -> dict:
        """The rows of a table per scene, in their order."""
        only = "" if id_scene is None else f"WHERE id_scene = {int(id_scene)}"
        found = {}
        for row in self.read_sql(f"SELECT * FROM {name_table} {only} ORDER BY id_scene, place").to_dicts():
            found.setdefault(row["id_scene"], []).append(row)
        return found


def _names(people: list, known: dict) -> list:
    """What a scene is called: the first of its people."""
    return [known[row["id_artist"]]["name_artist"] for row in people if row["id_artist"] in known][:QTY_NAMES]


def _artists(records: list) -> list:
    """The names of who most of the records are by."""
    qty = Counter(
        plain_name(artist["name_artist"]) for record in records for artist in record["artists"]
        if artist["name_artist"] and artist["id_artist"] not in NOBODY
    )
    return sorted(qty, key=lambda name: (-qty[name], name.casefold()))[:QTY_ARTISTS]
