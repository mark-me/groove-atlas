"""The collection by instrument: on how many albums each is, and who plays it."""

from collections import defaultdict

from app_explorer.discogs_extractor.same_artist import ones
from app_explorer.instruments import BY_KEY, SECTION_OF, SECTIONS, key_of, played
from app_explorer.missing import SQL_PRESSINGS
from app_explorer.names import NOBODY

from .keep import keep
from .paging import divide
from .people import SQL_CREDITS, People, by_year
from .stage import stage

# So many of a section are in the list at once
QTY_LISTED = 7
# So many players are shown at first, and then on a page, each with so many covers
QTY_PLAYERS, QTY_PER_PAGE, QTY_COVERS = 8, 100, 9


class Instruments(People):
    """Reads who plays what on the records of the collection. An album counts once, whatever pressings there are."""

    def on_stage(self) -> dict:
        """All instruments of the collection.

        Returns:
            dict: The `sections` with an instrument, each with its `instruments`: a `name`, a `key` for the address and on how
                many albums it is (`qty`), those on the most first. How many instruments there are (`qty`), on how many
                albums there is one (`qty_albums`), of how many (`qty_all`), and the drawing (`stage`).
        """
        return keep("instruments on stage", self.file_db, self._on_stage)

    def _on_stage(self) -> dict:
        players = self._players()
        sections = {name: [] for name in SECTIONS}
        for name, who in players.items():
            sections[SECTION_OF[name]].append({"name": name, "key": key_of(name), "qty": len(set().union(*who.values()))})
        for some in sections.values():
            some.sort(key=lambda one: (-one["qty"], one["name"]))
        found = [{"name": name, "instruments": some} for name, some in sections.items() if some]
        sql = f"SELECT COUNT(DISTINCT id_first) FROM {SQL_PRESSINGS}"
        return {
            "sections": found,
            "qty": len(players),
            "qty_albums": len(set().union(*(albums for who in players.values() for albums in who.values()))),
            "qty_all": self.read_sql(sql).item(),
            "stage": stage(found),
        }

    def instrument(self, key: str, page: int | None = None) -> dict | None:
        """An instrument with who plays it.

        Args:
            key (str): What it is called in the address.
            page (int | None): The page of all players, from 1. None for the first few.

        Returns:
            dict | None: Its `name`, its `key`, on how many albums it is (`qty`) and by how many (`qty_players`), the `page` and
                the `pages`, None and 1 for the first few, and the `players`, those on the most albums first: each with their
                picture, on how many albums they play it (`qty_records`) and the first of those `records` by year. None when no
                album has it.
        """
        name = BY_KEY.get(key)
        who = self._players().get(name)
        if not who:
            return None
        people, _ = self._known(who)
        order = sorted(who.keys() & people.keys(), key=lambda id_: (-len(who[id_]), people[id_]["name_artist"].casefold(), id_))
        pages = 1
        if page is None:
            shown = order[:QTY_PLAYERS]
        else:
            page, pages = divide(len(order), QTY_PER_PAGE, page)
            shown = order[(page - 1) * QTY_PER_PAGE : page * QTY_PER_PAGE]
        records = self._records({id_ for one in shown for id_ in who[one]})
        players = [
            people[id_] | {"qty_records": len(who[id_]), "records": sorted((records[one] for one in who[id_]), key=by_year)[:QTY_COVERS]}
            for id_ in shown
        ]
        self._add_pictures(players)
        return {
            "name": name, "key": key, "qty": len(set().union(*who.values())), "qty_players": len(order), "page": page, "pages": pages,
            "players": players,
        }

    def _players(self) -> dict:
        """Per instrument who plays it, each with the albums on which they do. Without who has no number at Discogs."""
        return keep("instruments", self.file_db, self._read_players)

    def _read_players(self) -> dict:
        sql = f"""
            SELECT DISTINCT pressing.id_first, c.id_artist, c.role FROM {SQL_CREDITS} c
            INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = c.id_release
            WHERE c.id_artist > 0 AND c.id_artist NOT IN {NOBODY}
        """
        found, one = defaultdict(lambda: defaultdict(set)), ones(self)
        for id_release, id_artist, role in self.read_sql(sql).iter_rows():
            for name in played(role):
                found[name][one.get(id_artist, id_artist)].add(id_release)
        return {name: dict(who) for name, who in found.items()}
