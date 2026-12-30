"""The open stars of the universe: albums you miss, next to those of yours they belong with."""

from app_explorer.missing import sql_missing, sql_to_fetch
from app_explorer.names import plain_name
from db_operations import DBStorage

from .releases import reasons

# So many are shown in a galaxy, those that fit best
SHOWN = 12


class OpenStars(DBStorage):
    """Reads the missed albums that a load found a place for."""

    def by_galaxy(self) -> dict:
        """What to show in each galaxy. What is hidden or was bought since is not in it.

        Returns:
            dict: Per galaxy a list, the one that fits best first. Each has its `type`, `id`, `title`,
                `year`, `url_cover` and who it is `by`, a `key` for in an address, its `id_group`, and
                `next_to`: the `id_release` of each album it belongs with, with the `reasons`. Empty in
                a database from before a load found them.
        """
        if not self.table_exists("open_star"):
            return {}
        next_to = {}
        sql = """
            SELECT n.type, n.id_album, place.id_release, n.people, n.styles, n.related FROM open_star_next n
            INNER JOIN album_place place ON place.id_album = n.id_other ORDER BY n.place
        """
        for type_album, id_album, id_release, *why in self.read_sql(sql).rows():
            next_to.setdefault((type_album, id_album), []).append({"id_release": id_release, "reasons": reasons(*why)})
        sql = f"""
            {sql_missing(self)}
            SELECT star.id_galaxy, star.id_group, m.type, m.id, MAX(m.title) AS title, MIN(m.year) AS year,
                COALESCE(MAX(NULLIF(album.url_cover, '')), MAX(NULLIF(m.url_thumb, ''))) AS url_cover,
                LIST(DISTINCT m.name_artist ORDER BY m.name_artist) AS artists
            FROM open_star star
            INNER JOIN missing m ON m.type = star.type AND m.id = star.id_album
            INNER JOIN album ON album.type = m.type AND album.id_album = m.id
            GROUP BY star.id_galaxy, star.id_group, star.place, m.type, m.id
            ORDER BY star.id_galaxy, star.place
        """
        found = {}
        for row in self.read_sql(sql).to_dicts():
            shown = found.setdefault(row.pop("id_galaxy"), [])
            belongs = next_to.get((row["type"], row["id"]), [])
            if len(shown) < SHOWN and belongs:
                by = ", ".join(plain_name(name) for name in row.pop("artists"))
                shown.append(row | {"by": by, "key": f"{row['type']}-{row['id']}", "next_to": belongs})
        return found

    def qty_to_come(self) -> int:
        """For how many missed albums a next load still gets the details, so they have no place yet."""
        if not self.table_exists("album"):
            return 0
        return self.read_sql(f"{sql_to_fetch(self)} SELECT count(*) FROM to_fetch").item()
