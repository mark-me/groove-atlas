"""The stars of the explorer: what is at each of them, and which one to begin at."""

from app_explorer.compare import folded
from app_explorer.journey import JourneyError, load_journey
from app_explorer.missing import SQL_STAR_ALBUM
from app_explorer.shopping import shopping_keys
from db_operations import DBStorage

from .keep import keep
from .own_way import says
from .reasons import reasons
from .ways import Ways

# So many albums are planets. All others of the star are in the belt around them
QTY_PLANETS = 9
# So many people of an album are named, and so many artists found or suggested to begin with
QTY_PEOPLE, QTY_FOUND, QTY_BEGIN = 5, 8, 6


class Stars(DBStorage):
    """Reads the stars that the last load has made."""

    def are_there(self) -> bool:
        """Whether there is a journey to make: a load has made the stars, and someone leads to another artist."""
        return self.table_exists("star") and bool(Ways(self.file_db).leaves())

    def star(self, id_star: int) -> dict | None:
        """A star by itself, None when it is not there, or not any more."""
        return next(iter(self.read_sql("SELECT * FROM star WHERE id_star = :id", id=id_star).to_dicts()), None)

    def light(self, nth: int) -> dict | None:
        """The star that is at a place in the list of all."""
        return next(iter(self.read_sql("SELECT * FROM star WHERE nth = :nth", nth=nth).to_dicts()), None)

    def road(self, stops: list) -> list:
        """The way that someone came, for the sky: for each stop that is still a star its place in the list, and whether no way led there.

        Args:
            stops (list): The stops, as `journey.py` has them.
        """
        ids = ", ".join({str(int(stop["star"])) for stop in stops}) or "NULL"
        places = dict(self.read_sql(f"SELECT id_star, nth FROM star WHERE id_star IN ({ids})").rows())
        found, is_cut = [], False
        for stop in stops:
            # After one that is gone there is no line to the next
            if stop["star"] in places:
                found.append([places[stop["star"]], is_cut or "tie" not in stop])
            is_cut = stop["star"] not in places
        return found

    def first_album(self, id_star: int) -> tuple | None:
        """The album to land on at a star, when none was chosen: the type and the id. None without a star.

        It is the first of the planets with a way on, and the first of all when none of them has one.
        """
        albums, ways = [(one["type"], one["id_album"]) for one in self._planets(id_star)], Ways(self.file_db)
        return next((album for album in albums if ways.from_album(ways.album(*album))), next(iter(albums), None))

    def of_artists(self) -> dict:
        """The artists of yours from whom there is a journey to make, each with their star."""
        return keep("star_doors", self.file_db, self._read_doors)

    def _read_doors(self) -> dict:
        if not self.table_exists("star_person"):
            return {}
        leaves = Ways(self.file_db).leaves()
        rows = self.read_sql("SELECT id_artist, id_star FROM star_person WHERE id_star IS NOT NULL").rows()
        return {id_artist: id_star for id_artist, id_star in rows if id_star in leaves}

    def of_record(self, id_release: int) -> tuple | None:
        """The album of a record of yours, when there is a journey to make from its star: the type and the id."""
        if not self.table_exists("star_album"):
            return None
        sql = f"SELECT a.type, a.id_album, a.id_star FROM star_album a INNER JOIN {SQL_STAR_ALBUM} one USING (type, id_album) WHERE one.id_release = :id"
        row = next(iter(self.read_sql(sql, id=id_release).to_dicts()), None)
        return (row["type"], row["id_album"]) if row and row["id_star"] in Ways(self.file_db).leaves() else None

    def begin(self) -> list:
        """Artists of yours to begin with: those of whom you have the most."""
        sql = f"SELECT id_star, name, qty_own FROM star WHERE id_star IN ({', '.join(map(str, sorted(Ways(self.file_db).leaves()))) or 'NULL'}) ORDER BY nth LIMIT {QTY_BEGIN}"
        return self.read_sql(sql).to_dicts()

    def find(self, text: str) -> list:
        """Artists by words of their name, those of yours first.

        Args:
            text (str): The words, also the beginning of them.

        Returns:
            list: Each with its `id_star`, `name` and how many records of theirs you have (`qty_own`).
        """
        words = folded([text])[text].split()
        if not words:
            return []
        name = "' ' || REGEXP_REPLACE(STRIP_ACCENTS(LOWER(name)), '[^\\p{L}\\p{N}]+', ' ', 'g')"
        sql = f"""
            SELECT id_star, name, qty_own FROM (SELECT *, {name} AS words FROM star)
            WHERE {' AND '.join(f"CONTAINS(words, :word_{nth})" for nth in range(len(words)))}
            ORDER BY qty_own > 0 DESC, TRIM(words) != :whole, qty_own DESC, qty_ties DESC, id_star LIMIT {QTY_FOUND}
        """
        return self.read_sql(sql, whole=" ".join(words), **{f"word_{nth}": f" {word}" for nth, word in enumerate(words)}).to_dicts()

    def place(self, type_album: str, id_album: int) -> dict | None:
        """All there is at an album: its star with its planets and the belt.

        Args:
            type_album (str): `master`, or `release` for what came out in one version only.
            id_album (int): Its id at Discogs, among those of that type.

        Returns:
            dict | None: The `album` as `Ways.album` gives it, with who is on it (`people`) and how many more (`qty_more`), the record of yours it
                is (`id_release`), None for one you do not have; the `star` with the page of the artist (`id_artist`); its `planets`, and the
                `belt`, from old to new; and how many albums there are (`qty`). None when there is no such album.
        """
        album = Ways(self.file_db).album(type_album, id_album)
        if album is None:
            return None
        star = self.star(album["id_star"])
        planets = self._planets(star["id_star"], album)
        shown = {(one["type"], one["id_album"]) for one in planets}
        sql = "SELECT type, id_album, year, is_own FROM star_album WHERE id_star = :id ORDER BY year NULLS LAST, type, id_album"
        belt = [one for one in self.read_sql(sql, id=star["id_star"]).to_dicts() if (one["type"], one["id_album"]) not in shown]
        sql = """
            SELECT p.name FROM star_tie t INNER JOIN star_person p USING (id_artist) WHERE t.type = :type AND t.id_album = :id
            ORDER BY t.kind != 'plays', p.id_star IS NULL, p.name
        """
        people = self.read_sql(sql, type=type_album, id=id_album)["name"].to_list()
        sql = f"SELECT MIN(id_release) FROM {SQL_STAR_ALBUM} WHERE type = :type AND id_album = :id"
        sql_artist = "SELECT MIN(id_artist) FROM star_person WHERE id_star = :id"
        return {
            "album": album | {
                "people": people[:QTY_PEOPLE], "qty_more": max(0, len(people) - QTY_PEOPLE),
                "id_release": self.read_sql(sql, type=type_album, id=id_album).item(),
            },
            "star": star | {"id_artist": self.read_sql(sql_artist, id=star["id_star"]).item()},
            "planets": planets, "belt": belt, "qty": len(planets) + len(belt),
        }

    def _planets(self, id_star: int, here: dict | None = None) -> list:
        """The albums of a star that are planets: where you are, those you have, and those most of your artists are on or most people have."""
        sql = f"""
            WITH qty AS (SELECT type, id_album, COUNT(*) AS qty FROM star_tie SEMI JOIN (SELECT type, id_album FROM star_album WHERE id_star = :id) USING (type, id_album) GROUP BY ALL)
            SELECT a.type, a.id_album, a.title, a.year, a.url_thumb, a.is_own FROM star_album a INNER JOIN star s USING (id_star) LEFT JOIN qty USING (type, id_album)
            WHERE a.id_star = :id
            ORDER BY a.type = :type AND a.id_album = :here DESC, a.is_own DESC, IF(s.qty_own > 0, 0, COALESCE(qty.qty, 0)) DESC, a.qty_has DESC, a.type, a.id_album
            LIMIT {QTY_PLANETS}
        """
        at = here or {"type": "", "id_album": 0}
        return self.read_sql(sql, id=id_star, type=at["type"], here=at["id_album"]).to_dicts()

    def logbook(self, stops: list, qty: int | None = None) -> list:
        """The stops of a journey as the pages show them, the last one first.

        Args:
            stops (list): The stops, as `journey.py` has them.
            qty (int | None): How many to give, counted from the last. None for all.

        Returns:
            list: Each stop with its number (`nth`), the `place` of its star in the list of all, the sentences `why` and `also`, the line for a moment without a reason (`says`), whether you have the artist by now (`is_yours`), whether
                the star is still there (`is_there`), and whether the album is on your list (`is_kept`).
        """
        shown = list(enumerate(stops, start=1))[-(qty or len(stops)) :]
        ids = ", ".join({str(int(stop["star"])) for _, stop in shown}) or "NULL"
        rows = self.read_sql(f"SELECT id_star, qty_own > 0 AS is_yours, nth FROM star WHERE id_star IN ({ids})").rows()
        stars, places = {id_star: is_yours for id_star, is_yours, _ in rows}, {id_star: nth for id_star, _, nth in rows}
        kept = shopping_keys(self.file_db)
        return [
            stop | reasons(stop.get("near"), stop.get("tie")) | {
                "says": says(stop.get("kind"), stop.get("line")), "nth": nth, "place": places.get(stop["star"]), "is_yours": stars.get(stop["star"], False), "is_there": stop["star"] in stars, "is_kept": (stop["type"], stop["id"]) in kept,
            }
            for nth, stop in reversed(shown)
        ]


def journey_of(file_db: str, guests: bool) -> dict | None:
    """The journey for the first page, of the owner or of the guests: where you are, by the `name` of the star and the `title` of the album, and how many stops that took (`qty`)."""
    try:
        stops = load_journey(file_db, guests)
    except JourneyError:
        # The explorer says what is wrong
        return None
    return {"name": stops[-1]["name"], "title": stops[-1]["title"], "qty": len(stops)} if stops and Stars(file_db).are_there() else None
