"""A trip through time: a record of the collection for each year of its music."""

from collections import defaultdict

from app_explorer.discogs_extractor.albums import Albums
from app_explorer.missing import SQL_PRESSINGS
from app_explorer.trip import TripError, year_of_trip
from db_operations import DBStorage

from .keep import keep
from .tuner import records_of

# With fewer years there is no trip
YEARS = 10


def trip(file_db: str, guests: bool, year: int | None = None, another: int = 0) -> dict | None:
    """The trip, and where who asks is on it.

    Args:
        file_db (str): The database.
        guests (bool): Whether a guest asks, and not the owner.
        year (int | None): The year to show, None for the one they are at.
        another (int): How many records of the year to go on: 0 for the one that stands for it.

    Returns:
        dict | None: The `year` with its `record`, whether that `has_another`, how many years there are (`qty`) and are `behind`,
            the `next` year, None at the end, the `first`, the `decades` with a place for each year, and what is wrong with
            the file (`problem`). None when there are too few years.
    """
    found = keep("trip", file_db, lambda: Trip(file_db).years())
    if len(found) < YEARS:
        return None
    problem = None
    if year is None:
        try:
            year = year_of_trip(file_db, guests)
        except TripError as e:
            problem = str(e)
    years = list(found)
    # A year can be gone, as its only record was sold
    year = years[0] if year is None else next((one for one in years if one >= year), years[-1])
    records, place = found[year], years.index(year)
    return {
        "year": year, "record": records[another % len(records)], "another": another % len(records) + 1, "has_another": len(records) > 1,
        "qty": len(years), "behind": place, "next": years[place + 1] if place + 1 < len(years) else None, "first": years[0],
        "decades": [
            {"name": f"{decade}s", "years": [{"year": one, "record": found[one][0] if one in found else None} for one in range(decade, decade + 10)]}
            for decade in range(years[0] // 10 * 10, years[-1] + 1, 10)
        ],
        "problem": problem,
    }


def on_the_way(file_db: str, guests: bool) -> dict | None:
    """The trip for the first page: only once who asks has gone on, and until the last year."""
    try:
        if year_of_trip(file_db, guests) is None:
            return None
    except TripError:
        # The page of the trip says what is wrong
        return None
    found = trip(file_db, guests)
    return found if found and found["behind"] and found["next"] else None


def choose(records: dict, artists: dict) -> dict:
    """Puts the record that stands for each year first, with no artist twice as far as that works.

    Args:
        records (dict): Per year its records, those to prefer first.
        artists (dict): Per record who it is by. Without anyone it is by "Various", and comes after all others.

    Returns:
        dict: The same by year from old to new, with the chosen one first and the others in their order.
    """
    taken, found = set(), {}
    # The years with the least to choose from go first
    for year in sorted(records, key=lambda year: (len(records[year]), year)):
        able = sorted(records[year], key=lambda record: (not artists[record], bool(artists[record] & taken)))
        taken |= artists[able[0]]
        found[year] = [able[0], *(record for record in records[year] if record != able[0])]
    return dict(sorted(found.items()))


class Trip(DBStorage):
    """Finds the records of the trip."""

    def are_there(self) -> bool:
        """Whether there are enough years of music for a trip."""
        return len({record["year"] for record in records_of(self.file_db).values() if record["year"]}) >= YEARS

    def years(self) -> dict:
        """Per year of the music its records, the one that stands for it first."""
        records = records_of(self.file_db)
        albums = Albums(file_db=self.file_db)
        leaders = albums.leaders()
        about = self._about()
        by_year = defaultdict(list)
        for id_release, record in records.items():
            if record["year"]:
                by_year[record["year"]].append(id_release)

        def order(id_release: int) -> tuple:
            pressed, qty_has = about.get(id_release, ((), 0))
            return records[id_release]["year"] not in pressed, -qty_has, id_release

        artists = {id_: leaders.get(albums.album_of[id_], set()) for id_ in records}
        chosen = choose({year: sorted(ids, key=order) for year, ids in by_year.items()}, artists)
        return {year: [records[id_] for id_ in ids] for year, ids in chosen.items()}

    def _about(self) -> dict:
        """Per album the years of its pressings, and how many people at Discogs have it: any version, or else the most of yours."""
        sql = f"""
            WITH stats AS (SELECT id_release, ARG_MAX(qty_has, dt_loaded) AS qty_has FROM release_stats GROUP BY id_release),
            master AS (SELECT id_master, MAX(qty_has) AS qty_has FROM artist_masters WHERE type = 'master' GROUP BY id_master)
            SELECT pressing.id_first, LIST(DISTINCT ci.year_released) AS pressed, COALESCE(MAX(master.qty_has), MAX(stats.qty_has), 0) AS qty_has
            FROM {SQL_PRESSINGS} pressing
            INNER JOIN collection_items ci ON ci.id_release = pressing.id_release
            LEFT JOIN stats ON stats.id_release = pressing.id_release
            LEFT JOIN master ON master.id_master = pressing.id_album
            GROUP BY pressing.id_first
        """
        return {row["id_first"]: (row["pressed"], row["qty_has"]) for row in self.read_sql(sql).to_dicts()}
