"""The road travelled: a journey, or a set, as a line through all stars with a list next to it."""

from app_explorer.missing import SQL_STAR_ALBUM
from app_explorer.shopping import shopping_keys
from db_operations import DBStorage

from .reasons import shown
from .sets import Sets
from .stars import Stars


class Road(DBStorage):
    """Gives the stops of a line through the stars.

    Each stop has the `place` of its star in the list of all, None when it is no star any more, the `name`, the sentence `why`, what it `says` without a reason, None with one or without a line for it, the `title` of the
    album with its `type` and `id` for the address, and the `line` that leads to it: "way" for what ties the two, "jump" for what you chose yourself,
    and None where there is none.
    """

    def of_journey(self, stops: list) -> dict:
        """The road of a journey.

        Args:
            stops (list): The stops, as `journey.py` has them.

        Returns:
            dict: The `stops` from the first to the last, each also with its number (`nth`) and whether the album `is_kept` for the shop; on how many
                stars that was (`qty_stars`), how many of those you do not have (`qty_others`), how many `flights`, and how many albums you kept (`qty_kept`).
        """
        found, before = [], None
        for stop in reversed(Stars(self.file_db).logbook(stops)):
            is_line = before is not None and before["place"] is not None and stop["place"] is not None and stop.get("kind") != "start"
            why = stop["why"] or {"start": "You left from here", "back": "You came back here"}.get(stop.get("kind"), "You chose this one yourself")
            before = {name: stop[name] for name in ("nth", "place", "name", "says", "title", "type", "id", "is_kept", "is_yours")} | {
                "why": why, "line": ("way" if "tie" in stop else "jump") if is_line else None,
            }
            found.append(before)
        stars = {stop["star"]: one["is_yours"] for stop, one in zip(stops, found, strict=True)}
        return {
            "stops": found, "qty_stars": len(stars), "qty_others": sum(not is_yours for is_yours in stars.values()),
            "flights": sum(stop.get("kind") != "start" for stop in stops), "qty_kept": len({(one["type"], one["id"]) for one in found if one["is_kept"]}),
        }

    def brought(self, stops: list) -> list:
        """The albums that you came by on a journey and do not have.

        Args:
            stops (list): The stops, as `journey.py` has them.

        Returns:
            list: Each album once, the last one first: its `type`, `id`, `title`, `year` and `url_thumb`, the `name` of the star, whether you have anything
                else by them (`is_yours`), the number of the last stop there (`nth`), and whether it `is_kept` for the shop.
        """
        last = {(stop["type"], stop["id"]): nth for nth, stop in enumerate(stops, start=1)}
        if not last:
            return []
        listed = ", ".join(f"('{'master' if type_album == 'master' else 'release'}', {int(id_album)})" for type_album, id_album in last)
        sql = f"""
            SELECT a.type, a.id_album AS id, a.title, a.year, a.url_thumb, s.name, s.qty_own > 0 AS is_yours
            FROM star_album a INNER JOIN star s USING (id_star) WHERE (a.type, a.id_album) IN ({listed}) AND NOT a.is_own
        """
        kept = shopping_keys(self.file_db)
        found = [row | {"nth": last[row["type"], row["id"]], "is_kept": (row["type"], row["id"]) in kept} for row in self.read_sql(sql).to_dicts()]
        return sorted(found, key=lambda row: -row["nth"])

    def of_set(self, one: dict) -> dict:
        """The line of a set along its artists.

        Args:
            one (dict): The set, as `app_explorer.sets` gives it.

        Returns:
            dict: Its `id`, its `name`, and the `stops`: a track each, with `why` for what ties it to the one before, "" when nothing is known.
        """
        found = []
        for nth, track in enumerate(Sets(self.file_db).shown(one)["tracks"], start=1):
            album = self._album(track["type"], track["id"])
            # Two tracks of one artist are at the same star
            is_line = bool(found) and album is not None and found[-1]["place"] not in (None, album["nth"])
            about = {"place": album["nth"], "type": album["type"], "id": album["id_album"]} if album else {"place": None, "type": track["type"], "id": track["id"]}
            found.append(about | {
                "nth": nth, "name": shown(track["by"]), "title": track["title"], "record": track["record"], "begins": track["begins"], "is_about": track["is_about"],
                "why": track["tie"], "line": ("way" if track["tie"] else "jump") if is_line else None,
            })
        return {"id": one["id"], "name": one["name"], "stops": found}

    def _album(self, type_album: str, id_album: int) -> dict | None:
        """The album of a track with its star. A set has the pressing of a record of yours, and the stars have its album."""
        sql = f"""
            SELECT a.type, a.id_album, s.nth FROM star_album a INNER JOIN star s USING (id_star)
            LEFT JOIN {SQL_STAR_ALBUM} one ON one.type = a.type AND one.id_album = a.id_album AND one.id_release = :id AND :type = 'release'
            WHERE one.id_release IS NOT NULL OR (a.type = :type AND a.id_album = :id) ORDER BY one.id_release IS NULL LIMIT 1
        """
        return next(iter(self.read_sql(sql, type=type_album, id=id_album).to_dicts()), None)
