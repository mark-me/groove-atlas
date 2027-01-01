"""The studios and halls where the albums of the collection were recorded and mixed."""

from app_explorer.missing import SQL_PRESSINGS
from app_explorer.names import plain_name

from .keep import keep
from .people import People, by_year

# What Discogs calls it. Mastering is not in it, as that seldom is why a record sounds as a room
RECORDED = ("Recorded At", "Engineered At", "Produced At", "Overdubbed At", "Tracking At")
MIXED = ("Mixed At", "Remixed At")
# From so many albums on a studio is on Places, so many of them at first, each with so many covers
QTY_SEVERAL, QTY_SHOWN, QTY_COVERS = 2, 12, 5


class Studios(People):
    """Reads where the albums were made. An album counts once for each studio, with those of all its pressings."""

    def most(self, with_all: bool = False) -> dict:
        """The studios where the most albums were recorded.

        Args:
            with_all (bool): Whether to give all with several albums, and not only the first.

        Returns:
            dict: Whether a load has looked for them (`has_looked`), how many there are where something was recorded (`qty`)
                and with several albums (`qty_several`), of how many albums it is known (`qty_albums`) and of how many
                there are (`qty_all`), and the `most`, those with the most albums first: each its `id_studio`, `name`, how many
                were recorded there (`qty`), how many others were only mixed there (`qty_mixed`), and the first of its
                `records` by year.
        """
        has_looked = self.table_exists("release_companies")
        rooms = {id_: room for id_, room in self._rooms().items() if room["recorded"]} if has_looked else {}
        several = [id_ for id_, room in rooms.items() if len(room["recorded"]) >= QTY_SEVERAL]
        several.sort(key=lambda id_: (-len(rooms[id_]["recorded"]), rooms[id_]["name"].casefold(), id_))
        shown = several if with_all else several[:QTY_SHOWN]
        records = self._records({id_release for id_ in shown for id_release in rooms[id_]["recorded"]})
        return {
            "has_looked": has_looked,
            "qty": len(rooms),
            "qty_several": len(several),
            "qty_albums": len(set().union(*(room["recorded"] for room in rooms.values()))),
            "qty_all": self.read_sql(f"SELECT COUNT(DISTINCT id_first) FROM {SQL_PRESSINGS}").item(),
            "most": [
                {
                    "id_studio": id_,
                    "name": rooms[id_]["name"],
                    "qty": len(rooms[id_]["recorded"]),
                    "qty_mixed": len(rooms[id_]["mixed"] - rooms[id_]["recorded"]),
                    "records": self._in_order(records, rooms[id_]["recorded"])[:QTY_COVERS],
                }
                for id_ in shown
            ],
        }

    def all(self) -> list:
        """All studios and halls, each its `id_studio`, its `name`, and how many albums were recorded or mixed there (`qty`)."""
        return [{"id_studio": id_, "name": room["name"], "qty": len(room["recorded"] | room["mixed"])} for id_, room in self._rooms().items()]

    def studio(self, id_studio: int) -> dict | None:
        """One studio with its albums.

        Args:
            id_studio (int): The id of the studio at Discogs.

        Returns:
            dict | None: Its `name`, the albums that were `recorded` there and those that were only `mixed` there, by the year
                of the music, and the first and the last of the `years` of those recorded, None when no year is known. None
                when no album was made there.
        """
        room = self._rooms().get(id_studio)
        if room is None:
            return None
        records = self._records(room["recorded"] | room["mixed"])
        recorded = self._in_order(records, room["recorded"])
        years = [record["year"] for record in recorded if record["year"]]
        return {
            "name": room["name"],
            "recorded": recorded,
            "mixed": self._in_order(records, room["mixed"] - room["recorded"]),
            "years": (years[0], years[-1]) if years else None,
        }

    def of_record(self, id_release: int) -> list:
        """Where the album of a record was made.

        Args:
            id_release (int): The id of the release, any of its pressings.

        Returns:
            list: The studios, those where it was recorded first and then by name: each its `id_studio`, `name`, whether it
                was recorded there (`is_recorded`) and mixed (`is_mixed`), and how many albums were made there (`qty`).
        """
        sql = f"SELECT id_first FROM {SQL_PRESSINGS} WHERE id_release = :id"
        first = next(iter(self.read_sql(sql, id=id_release)["id_first"]), None)
        found = [
            {
                "id_studio": id_,
                "name": room["name"],
                "is_recorded": first in room["recorded"],
                "is_mixed": first in room["mixed"],
                "qty": len(room["recorded"] | room["mixed"]),
            }
            for id_, room in self._rooms().items()
            if first in room["recorded"] or first in room["mixed"]
        ]
        return sorted(found, key=lambda one: (not one["is_recorded"], one["name"].casefold(), one["id_studio"]))

    def _rooms(self) -> dict:
        """Per studio its `name`, and the albums that were `recorded` and `mixed` there, each by the pressing added first."""
        return keep("studios", self.file_db, self._read_rooms)

    def _read_rooms(self) -> dict:
        if not self.table_exists("release_companies"):
            return {}
        sql = f"""
            SELECT DISTINCT c.id_company, c.name_company, c.role, pressing.id_first FROM release_companies c
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = c.id_release
            WHERE c.id_company > 0 AND c.role IN {RECORDED + MIXED}
            ORDER BY ALL
        """
        rooms = {}
        for id_, name, role, id_first in self.read_sql(sql).iter_rows():
            room = rooms.setdefault(id_, {"name": plain_name(name), "recorded": set(), "mixed": set()})
            room["recorded" if role in RECORDED else "mixed"].add(id_first)
        return rooms

    @staticmethod
    def _in_order(records: dict, ids: set) -> list:
        return sorted((records[id_] for id_ in ids if id_ in records), key=by_year)
