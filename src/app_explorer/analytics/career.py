"""A career: in which corners of the collection someone played, with whom, and when."""

from collections import Counter, defaultdict
from statistics import median

from app_explorer.discogs_extractor.albums import Albums
from app_explorer.discogs_extractor.alike import LINE_UP
from app_explorer.discogs_extractor.same_artist import names_of, one_of

from .keep import keep
from .people import People
from .tape import tape
from .universe import Universe, name_of

# Someone is on so many albums with a year, with so many of them in each of two galaxies
ALBUMS, OF_EACH = 5, 2
# Someone who is on so many other albums of a galaxy is a reason for an album to be there
OFTEN = 3
# A track is named after at most so many artists
QTY_NAMES = 3


def career(person: int, albums: list, years: dict, galaxy: dict, leaders: dict) -> list:
    """The galaxies someone played in, the earliest first.

    The albums by one artist stay together, in the galaxy with most of them: a band whose albums
    have different styles at Discogs is one job, not two. Only someone's own albums are where they
    are, as those show how their own music changed.

    Args:
        person (int): Who it is about.
        albums (list): The albums they are on.
        years (dict): Per album its year.
        galaxy (dict): Per album its galaxy, without the loose ones.
        leaders (dict): Per album the artists it is by, as `leader` in alike.py gives them.

    Returns:
        list: Each with the `galaxy`, its `albums` by year, the artists they are `with`, those on the
            most first, and the `middle` of the years. Empty when there is too little to show.
    """
    dated = sorted((a for a in albums if years.get(a) and a in galaxy), key=lambda a: (years[a], a))
    by = defaultdict(Counter)
    for album in dated:
        for artist in leaders.get(album, ()):
            by[artist][galaxy[album]] += 1
    found = defaultdict(list)
    for album in dated:
        others = [x for x in leaders.get(album, ()) if x != person]
        home = galaxy[album]
        if others and person not in leaders[album]:
            artist = min(others, key=lambda x: (-by[x].total(), x))
            home = min(by[artist], key=lambda g: (-by[artist][g], g))
        found[home].append(album)
    if len(dated) < ALBUMS or sum(len(on) >= OF_EACH for on in found.values()) < 2:
        return []
    steps = []
    for part, on in found.items():
        artists = Counter(x for a in on for x in leaders.get(a, ()))
        steps.append({
            "galaxy": part,
            "albums": on,
            "with": sorted(artists, key=lambda x: (-artists[x], x)),
            "middle": median(years[a] for a in on),
        })
    return sorted(steps, key=lambda s: (s["middle"], s["galaxy"]))


def because(mine: set, album: int, mates: list, people: dict, styles: dict) -> dict:
    """Why an album is in its galaxy: who and which styles it shares with the others there.

    Args:
        mine (set): Whose career it is, and the groups named after them. That they are on it is no reason.
        album (int): The album.
        mates (list): The albums of the galaxy.
        people (dict): Per album who is on it.
        styles (dict): Per album its styles.

    Returns:
        dict: The `people` who are on at least `OFTEN` others, and the `styles`, both with the
            number of other albums, at most two of each and the most first.
    """
    others = [a for a in mates if a != album]
    who = Counter(p for a in others for p in (people.get(album, set()) & people.get(a, set())) - mine)
    which = Counter(s for a in others for s in styles.get(album, set()) & styles.get(a, set()))
    return {
        "people": sorted(((p, n) for p, n in who.items() if n >= OFTEN), key=lambda x: (-x[1], x[0]))[:2],
        "styles": sorted(which.items(), key=lambda x: (-x[1], x[0]))[:2],
    }


def galaxies_of(file_db: str, id_artist: int, person: dict | None) -> dict | None:
    """The career of someone, as tracks on a tape: a galaxy takes the place of a musician.

    Args:
        file_db (str): The database.
        id_artist (int): Who it is about.
        person (dict | None): What they did on the records, as `People.person` gives it.

    Returns:
        dict | None: As `tape` gives it, each track with its `id_galaxy`, the `name` after whom they
            played with and that of the `galaxy`, and each block with `what` they did and `why` it
            is there. `qty_off` is how many of the albums are not on it. None when there is too
            little to show, or no load has divided the albums yet.
    """
    db = Universe(file_db)
    if not db.is_there():
        return None
    # A career goes on under another name
    one = one_of(db, id_artist)
    names = names_of(db, {one})
    if not _is_on_enough(db, names):
        return None
    albums = keep("career", file_db, lambda: _Collection(file_db))
    # Who an album is by does not need to have a role on it
    roles = {album: [] for album, on in albums.people.items() if one in on and len(on) <= LINE_UP}
    others = (People(file_db=file_db).person(id_) for id_ in sorted(names) if id_ != id_artist)
    for found in filter(None, (person, *others)):
        for record in found["records"] + found["made"] + found["own_records"]:
            on = roles.get(albums.album_of.get(record["id_release"]), [])
            on += [role for role in record["roles"] if role not in on]
    steps = career(one, list(roles), albums.years, albums.galaxy, albums.leaders)
    if not steps:
        return None
    records, tracks = {}, []
    for step in steps:
        for album in step["albums"]:
            id_release = albums.first[album]
            records[id_release] = {
                "title": albums.titles[id_release],
                "year": albums.years[album],
                "artists": [albums.names[id_] for id_ in sorted(albums.artists.get(album, ())) if id_ in albums.names],
                "what": ", ".join(roles[album]),
                "why": albums.why(one, album, step["galaxy"]),
            }
        tracks.append({
            "id_galaxy": step["galaxy"],
            "name": _named([albums.names[id_] for id_ in step["with"] if id_ in albums.names and id_ != one], step["with"][:1] == [one]),
            "galaxy": albums.called[step["galaxy"]],
            "credits": [{"id_release": albums.first[album], "roles": roles[album]} for album in step["albums"]],
        })
    return tape(tracks, records) | {"qty_off": len(roles) - len(records)}


def _is_on_enough(db: Universe, names: dict) -> bool:
    """Whether someone with these names can have a career. It saves reading all the albums, which takes a second after a load."""
    sql = f"""
        SELECT COUNT(DISTINCT id_release) FROM (
            SELECT id_release, id_artist FROM release_credits
            UNION SELECT id_release, id_artist FROM release_track_artists
            UNION SELECT id_release, id_artist FROM release_artists
        ) WHERE id_artist IN ({", ".join(map(str, names))}) AND id_release IN (SELECT id_release FROM collection_items)
    """
    return db.read_sql(sql).item() >= ALBUMS


def _named(artists: list, is_own: bool) -> str:
    """What a track is called: whom someone played with there, after their own albums when those are the most."""
    names = (["Their own albums"] if is_own else []) + artists
    return ", ".join(names[:QTY_NAMES]) or "Their own albums"


class _Collection:
    """What the careers need of all the albums."""

    def __init__(self, file_db: str) -> None:
        albums, universe = Albums(file_db=file_db), Universe(file_db)
        self.album_of, self.first, self.names = albums.album_of, albums.first, albums.names
        self.artists, self.people, self.styles = albums.artists, albums.people, albums.styles
        self.years, self.leaders = albums.years(), albums.leaders()
        self.titles = dict(universe.read_sql("SELECT id_release, title FROM collection_items").rows())
        number = {id_album: album for album, id_album in enumerate(albums.ids)}
        rows = universe.read_sql("SELECT id_album, id_galaxy FROM album_place WHERE id_galaxy IS NOT NULL").rows()
        self.galaxy = {number[id_album]: id_galaxy for id_album, id_galaxy in rows if id_album in number}
        self.mates = defaultdict(list)
        for album, id_galaxy in self.galaxy.items():
            self.mates[id_galaxy].append(album)
        self.called = {
            one["id_galaxy"]: name_of(one) or ", ".join(one["styles"]) or "Other"
            for one in universe.galaxies()
        }

    def why(self, person: int, album: int, id_galaxy: int) -> str:
        """Why an album is on the track of a galaxy, in a sentence."""
        if self.galaxy[album] != id_galaxy:
            by = " and ".join(self.names[id_] for id_ in sorted(self.leaders[album]) if id_ in self.names)
            return f"It is here with the other albums by {by or 'the same artist'}."
        name = self.names.get(person, "").casefold()
        mine = {person} | {id_ for id_ in self.people.get(album, ()) if name and name in self.names.get(id_, "").casefold()}
        found = because(mine, album, self.mates[id_galaxy], self.people, self.styles)
        reasons = [(self.names[id_], qty) for id_, qty in found["people"] if id_ in self.names] + found["styles"]
        if not reasons:
            return "Discogs says too little about it to tell why it is here."
        return f"What ties it to the {len(self.mates[id_galaxy]) - 1:,} others here: " + ", ".join(
            f"{name} (on {qty:,})" for name, qty in reasons
        ) + "."
