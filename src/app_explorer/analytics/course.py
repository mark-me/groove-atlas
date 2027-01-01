"""The way to an artist that the owner has set a course to, along people and albums."""

import igraph as ig
import numpy as np

from db_operations import DBStorage

from .keep import keep
from .ways import COMPILATION, Ways

# An album with more of the people who are on your records says little of who is tied to whom
CROWD = 12
# What a step costs: to or from the star of their own, and along someone who is on other albums
OWN, TIE, EACH_TEN = 0.3, 0.55, 0.35

# The albums by which a person is tied to a star, with whether there are too many on it
_SQL_TIES = f"""
    SELECT t.id_artist, a.id_star, a.type, a.id_album, a.is_own, a.qty_has,
        qty.qty > {CROWD} OR (t.kind = 'track' AND qty.qty > {COMPILATION}) AS is_crowded
    FROM star_tie t INNER JOIN star_album a USING (type, id_album)
    INNER JOIN (SELECT type, id_album, COUNT(*) AS qty FROM star_tie GROUP BY ALL) qty USING (type, id_album)
"""


class Course(DBStorage):
    """Finds the way from a star to another one.

    Someone who is on a few records tells more than someone who is on hundreds, so a step along the first costs less. Without that
    every course goes by way of the same few people.
    """

    def steps(self, id_from: int, id_to: int) -> list | None:
        """The way from a star to another.

        Args:
            id_from (int): The star where you are.
            id_to (int): The star to go to.

        Returns:
            list | None: For each jump who ties the two (`person`), and the star it leads to (`id_star`). Empty when you are there, None without a known way.
        """
        if id_from == id_to:
            return []
        graph, people, stars, weight, is_crowded = keep("course", self.file_db, self._read)
        at, to = (np.searchsorted(stars, one) for one in (id_from, id_to))
        if any(place == len(stars) or stars[place] != one for place, one in ((at, id_from), (to, id_to))):
            return None
        # On the way a crowded album is no tie. Of where it goes to it can be the only one there is
        cost = np.where(is_crowded, np.inf, weight)
        last = graph.incident(int(to))
        cost[last] = weight[last]
        path = graph.get_shortest_path(int(at), int(to), weights=cost.tolist())
        # Without a way igraph can still give one along what is ruled out
        if not path or not np.isfinite(sum(cost[graph.get_eid(one, other)] for one, other in zip(path, path[1:], strict=False))):
            return None
        return [{"person": int(people[person - len(stars)]), "id_star": int(stars[star])} for person, star in zip(path[1::2], path[2::2], strict=True)]

    def next_way(self, here: dict, steps: list) -> dict | None:
        """The first step of a course as one of the ways on from an album.

        Args:
            here (dict): The album, as `Ways.album` gives it.
            steps (list): The course, as `steps` gives it.

        Returns:
            dict | None: The way, as in `Ways.from_album`, None without a step.
        """
        if not steps:
            return None
        ways, person, id_star = Ways(self.file_db), steps[0]["person"], steps[0]["id_star"]
        on_here = self._is_on(person, here)
        at = here if on_here else self._album_of(person, here["id_star"], ways)
        to = self._album_of(person, id_star, ways)
        return ways.tie("course", person, at, to) if at and to else None

    def places(self, steps: list) -> list:
        """The stars of a course by their place in the list of all, for the sky."""
        ids = [step["id_star"] for step in steps]
        if not ids:
            return []
        nth = dict(self.read_sql(f"SELECT id_star, nth FROM star WHERE id_star IN ({', '.join(map(str, ids))})").rows())
        return [nth[one] for one in ids]

    def _is_on(self, person: int, album: dict) -> bool:
        sql = """
            SELECT COUNT(*) FROM (
                SELECT id_artist FROM star_tie WHERE type = :type AND id_album = :id UNION ALL SELECT id_artist FROM star_person WHERE id_star = :star
            ) WHERE id_artist = :person
        """
        return bool(self.read_sql(sql, type=album["type"], id=album["id_album"], star=album["id_star"], person=person).item())

    def _album_of(self, person: int, id_star: int, ways: Ways) -> dict | None:
        """The album of a star that someone is on: the star is their own, or else one without a crowd when there is any, yours first."""
        sql = f"""
            SELECT type, id_album FROM (
                SELECT type, id_album, is_own, qty_has, is_crowded FROM ({_SQL_TIES}) WHERE id_artist = :person AND id_star = :star
                UNION ALL SELECT a.type, a.id_album, a.is_own, a.qty_has, false FROM star_album a INNER JOIN star_person p USING (id_star)
                WHERE p.id_artist = :person AND a.id_star = :star
            ) ORDER BY is_crowded, is_own DESC, qty_has DESC, type, id_album LIMIT 1
        """
        found = self.read_sql(sql, person=person, star=id_star).rows()
        return ways.album(*found[0]) if found else None

    def _read(self) -> tuple:
        """Everyone and every star as the points of a graph, the stars first."""
        ties = self.read_sql(f"""
            SELECT id_artist, id_star, BOOL_AND(is_crowded) AS is_crowded, false AS is_own FROM ({_SQL_TIES}) GROUP BY id_artist, id_star
            UNION ALL SELECT id_artist, id_star, false, true FROM star_person WHERE id_star IS NOT NULL
        """)
        stars, star = np.unique(ties["id_star"].to_numpy(), return_inverse=True)
        people, person = np.unique(ties["id_artist"].to_numpy(), return_inverse=True)
        qty = np.bincount(person)
        weight = np.where(ties["is_own"].to_numpy(), OWN, TIE + EACH_TEN * np.log10(qty)[person])
        graph = ig.Graph(n=len(stars) + len(people), edges=np.stack([star, person + len(stars)], 1))
        return graph, people, stars, weight, ties["is_crowded"].to_numpy()
