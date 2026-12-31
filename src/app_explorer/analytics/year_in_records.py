"""The story of a year: what came in, and what that brought to the collection."""

import calendar
import datetime as dt
from collections import Counter, defaultdict

from app_explorer.discogs_extractor.alike import LINE_UP

from .artists import SQL_ALBUMS
from .brought import brought_of
from .growth import Added, entered_until
from .keep import keep
from .universe import Universe, name_of

# With fewer albums than this there is no story, only what came in
FEW = 5
# A galaxy grew when so many albums of the year are in it, and a record tied when it did so many artists
IN_GALAXY, TIED = 3, 2
# In sight at first: new artists, albums of the galaxy, and artists that were tied
QTY_NEW, QTY_GALAXY, QTY_TIED = 6, 12, 6
# The birthdays that are round
ROUND = (100, 75, 50, 25)


def years_with_page(file_db: str, today: dt.date) -> list:
    """The years that have a page, the last first. Not those in which the collection was being entered.

    Args:
        file_db (str): The database.
        today (dt.date): The day, as this year has a page too.
    """
    days = [day for day in Added(file_db).days() if day <= today]
    if not days:
        return []
    until = entered_until(days)
    first = until.year + 1 if until else min(days).year
    # Without anything since the start there is nothing to look back on
    return list(range(today.year, first - 1, -1)) if max(days).year >= first else []


def year_of_card(file_db: str, today: dt.date) -> dict | None:
    """The year that the first page leads to, from 1 December until 31 January.

    Returns:
        dict | None: The `year`, how many albums came in (`qty`), and whether it is not over (`so_far`). None
            on another day, or when the year has no page or no albums.
    """
    if today.month not in (12, 1):
        return None
    year = today.year if today.month == 12 else today.year - 1
    if year not in years_with_page(file_db, today):
        return None
    qty = sum(day.year == year for day in brought_of(file_db).day.values())
    return {"year": year, "qty": qty, "so_far": year == today.year} if qty else None


def year_in_records(file_db: str, records: dict, year: int, today: dt.date) -> dict:
    """What a year brought. The page of it has a part for each that is not None or empty.

    Args:
        file_db (str): The database.
        records (dict): The collection, as `Tuner.records` gives it.
        year (int): One of `years_with_page`.
        today (dt.date): The day.

    Returns:
        dict: The `year`, how many albums came in (`qty`), whether it is not over (`so_far`), and the `months`, each
            with its `name` and its `records`. With `FEW` albums or more also the `artists` that are new, the
            `styles` that are, the `galaxy` that got a larger part than the year before, the record that `tied`
            the most, the `oldest` and `newest` music, and the `birthdays` of the next year.
    """
    return keep("year_in_records", file_db, lambda: Year(file_db, records, year).story(today), year, today)


class Year:
    """Works out the parts of the page of a year.

    Attributes:
        came (list): The numbers of the albums of the year, in the order in which they came.
        start (int): The first number of the year: what is below it was there before.
    """

    def __init__(self, file_db: str, records: dict, year: int) -> None:
        """Finds the albums of the year. For the arguments see `year_in_records`."""
        self.file_db, self.records, self.year = file_db, records, year
        self.all = brought_of(file_db)
        self.came = self._of(year)
        self.start = self.came[0] if self.came else 0

    def story(self, today: dt.date) -> dict:
        """The parts, as `year_in_records` gives them."""
        months = [
            {"name": calendar.month_name[month], "records": [self._record(a) for a in self.came if self.all.day[a].month == month]}
            for month in range(1, 13)
        ]
        found = {"year": self.year, "qty": len(self.came), "so_far": self.year == today.year, "months": months}
        if len(self.came) < FEW:
            return found
        of_music = {
            id_ for id_, is_of_music in self.all.albums.read_sql(f"SELECT id_release, is_of_music FROM {SQL_ALBUMS}").rows() if is_of_music
        }
        return found | {
            "artists": self.artists(), "styles": self.styles(), "galaxy": self.galaxy(), "tied": self.tied(),
            **self.oldest_and_newest(of_music), "birthdays": self.birthdays(of_music),
        }

    def artists(self) -> list:
        """The artists of whom there was nothing before, those with the most albums of the year first, each with a `record`."""
        first, qty = {}, Counter()
        for album in self.came:
            new, record = self.all.new_artists(album, self.start), self._record(album)
            for artist in record["artists"]:
                if artist["has_page"] and artist["id_artist"] in new:
                    first.setdefault(artist["id_artist"], artist | {"record": record})
                    qty[artist["id_artist"]] += 1
        return sorted(first.values(), key=lambda artist: -qty[artist["id_artist"]])

    def styles(self) -> list:
        """The styles that no album had before, in the order in which they came, each with its `name` and first `record`."""
        first = {}
        for album in self.came:
            for style in self.all.new_styles(album, self.start):
                first.setdefault(style, self._record(album))
        return [{"name": name, "record": record} for name, record in first.items()]

    def galaxy(self) -> dict | None:
        """The galaxy that got the most more of this year than of the one before.

        Returns:
            dict | None: Its `id_galaxy` and `name`, the part of this year and of the year `before` in percent
                (`part`, `part_before`), and its `records` of this year. None when no galaxy did, or when the
                year before does not say when things came.
        """
        db = Universe(file_db=self.file_db)
        before = [album for album in self._of(self.year - 1) if self.all.day[album] not in self.all.entered]
        if not db.is_there() or not before:
            return None
        galaxies = {galaxy["id_galaxy"]: name_of(galaxy) for galaxy in db.galaxies()}
        rows = db.read_sql("SELECT id_release, id_galaxy FROM album_place WHERE id_galaxy IS NOT NULL").rows()
        of = {self.all.albums.album_of[id_]: galaxy for id_, galaxy in rows if id_ in self.all.albums.album_of}
        now, then = (Counter(of[album] for album in some if album in of) for some in (self.came, before))
        if len(galaxies) < 2 or not then:
            return None

        def part(count: Counter, galaxy: int) -> float:
            return 100 * count[galaxy] / sum(count.values())

        able = [one for one, qty in now.items() if qty >= IN_GALAXY and galaxies.get(one) and round(part(now, one)) > round(part(then, one))]
        if not able:
            return None
        best = max(able, key=lambda one: (part(now, one) - part(then, one), -one))
        return {
            "id_galaxy": best, "name": galaxies[best], "part": round(part(now, best)), "part_before": round(part(then, best)),
            "records": [self._record(album) for album in self.came if of.get(album) == best],
        }

    def tied(self) -> dict | None:
        """The record that was the first to tie its artist to the most artists who were there already.

        Two artists are tied by someone who plays with both. An album with more players than `LINE_UP` ties
        nobody, as it would tie everyone.

        Returns:
            dict | None: The `record`, and the artists `to` whom it tied, those by the most people first. Each has
                a `name`, `id_artist`, a `record` of theirs, and the names of `who` play with both, without the
                artist itself. None when no record tied `TIED` artists.
        """
        names, last = self.all.albums.names, self.came[-1]
        # Per person the artists on whose albums they play, each with the first of those, and which artists are tied
        plays_with, tied, best = defaultdict(dict), set(), None
        for album in range(last + 1):
            heads, players = self.all.leaders.get(album, set()), self.all.players.get(album, set())
            if not heads or len(players) > LINE_UP:
                continue
            found = defaultdict(set)
            for person in players:
                for artist in plays_with[person].keys() - heads:
                    if not any((head, artist) in tied for head in heads):
                        found[artist].add(person)
            tied |= {pair for artist in found for head in heads for pair in ((head, artist), (artist, head))}
            for person in players:
                for head in heads:
                    plays_with[person].setdefault(head, album)
            if album >= self.start and album in self.all.day and len(found) > (len(best[1]) if best else TIED - 1):
                best = album, found
        if not best:
            return None
        album, found = best
        # One of the album that ties, not one that came after it
        first = {artist: min(plays_with[person][artist] for person in people) for artist, people in found.items()}
        to = [
            {
                "id_artist": artist, "name": names.get(artist, ""), "record": self._record(first[artist]),
                "who": sorted((names[person] for person in people - {artist}), key=str.casefold),
            }
            for artist, people in found.items()
        ]
        return {"record": self._record(album), "to": sorted(to, key=lambda one: (-len(one["who"]), one["name"].casefold()))}

    def oldest_and_newest(self, of_music: set) -> dict:
        """The `oldest` and the `newest` music of the year, both None when that is from one year."""
        dated = [record for record in map(self._record, self.came) if record["id_release"] in of_music and record["year"]]
        if len({record["year"] for record in dated}) < 2:
            return {"oldest": None, "newest": None}
        return {"oldest": min(dated, key=lambda one: one["year"]), "newest": max(dated, key=lambda one: one["year"])}

    def birthdays(self, of_music: set) -> list:
        """The albums that are a round number of years old in the next year, of all that were there by then.

        Args:
            of_music (set): The records of which the year of the music is known.

        Returns:
            list: The oldest first, each with its `age` and its `records`, by title.
        """
        numbers = self.all.albums.album_of
        last = self.came[-1]
        found = defaultdict(list)
        for id_release, record in self.records.items():
            if id_release in of_music and record["year"] and numbers[id_release] <= last:
                found[self.year + 1 - record["year"]].append(record)
        return [{"age": age, "records": found[age]} for age in ROUND if age in found]

    def _of(self, year: int) -> list:
        """The numbers of the albums that came in a year."""
        return sorted(album for album, day in self.all.day.items() if day.year == year)

    def _record(self, album: int) -> dict:
        return self.records[self.all.albums.first[album]]
