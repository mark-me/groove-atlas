"""The duos: who played together for one artist of the collection after another."""

from collections import Counter, defaultdict
from itertools import combinations

from app_explorer.discogs_extractor.albums import Albums
from app_explorer.instruments import key_of

from .instruments import Instruments
from .keep import keep
from .paging import divide
from .people import by_year

# For so many artists, on as many albums, two people are a duo. Counting albums alone gives the bands someone has the most of
QTY_ARTISTS = 3
# With more players on an album, such as an orchestra, two of them did not have to meet
MOST_PLAYERS = 25
# With fewer duos there is nothing to choose from
QTY_LEAST = 5
# So many are shown at first, and then on a page, each with so many covers
QTY_DUOS, QTY_PER_PAGE, QTY_COVERS = 12, 60, 5


def duos(playing: dict, artists: dict, bands: dict) -> list:
    """The pairs who play together for several artists.

    Args:
        playing (dict): Per album who plays or sings on it.
        artists (dict): Per album who it is by, where a group and the one who leads it are the same. An album without
            any does not count.
        bands (dict): Per album the members of each group it is by. Two members of one of them are no duo on it.

    Returns:
        list: Each with the `pair`, the `albums` and for how many artists those are (`qty_artists`). Those for the most
            artists first, then those on the most albums. An album by several artists counts for one of them.
    """
    together = defaultdict(set)
    for album, who in playing.items():
        if artists.get(album) and len(who) <= MOST_PLAYERS:
            for pair in combinations(sorted(who), 2):
                if not any(members.issuperset(pair) for members in bands.get(album, ())):
                    together[pair].add(album)
    found = [
        {"pair": pair, "albums": albums, "qty_artists": one_after_another([artists[album] for album in sorted(albums)])}
        for pair, albums in together.items() if len(albums) >= QTY_ARTISTS
    ]
    found = [duo for duo in found if duo["qty_artists"] >= QTY_ARTISTS]
    return sorted(found, key=lambda duo: (-duo["qty_artists"], -len(duo["albums"]), duo["pair"]))


def one_after_another(by: list) -> int:
    """For how many artists some albums are, when each album is for one of those it is by.

    Otherwise one session with five leaders would count as five artists. Which one an album is for is chosen so that there are
    the most artists.

    Args:
        by (list): Per album the artists it is by.
    """
    album_of = {}

    def place(album: int, tried: set) -> bool:
        for artist in by[album] - tried:
            tried.add(artist)
            # Free, or the album that has it can be for another one
            if artist not in album_of or place(album_of[artist], tried):
                album_of[artist] = album
                return True
        return False

    return sum(place(album, set()) for album in range(len(by)))


class Duos(Instruments):
    """Reads who played together for several artists. An album counts once, whatever pressings there are."""

    def has_any(self) -> bool:
        """Whether there are enough of them for a page."""
        return len(self.pairs()) >= QTY_LEAST

    def all(self, page: int | None = None) -> dict:
        """The duos of the collection.

        Args:
            page (int | None): The page of all of them, from 1. None for the first few.

        Returns:
            dict: How many there are (`qty`), the `page` and the `pages`, None and 1 for the first few, and the `duos`:
                each with two `people`, with their picture and what they mostly `play` together, for how many artists
                (`qty_artists`) and on how many albums (`qty_records`) that is, and the first of those `records` by year.
        """
        found, pages = self.pairs(), 1
        if page is None:
            shown = found[:QTY_DUOS]
        else:
            page, pages = divide(len(found), QTY_PER_PAGE, page)
            shown = found[(page - 1) * QTY_PER_PAGE : page * QTY_PER_PAGE]
        people, _ = self._known({id_ for duo in shown for id_ in duo["pair"]})
        self._add_pictures(list(people.values()))
        records = self._records({album for duo in shown for album in duo["albums"]})
        on = self._on_albums()
        return {
            "qty": len(found), "page": page, "pages": pages,
            "duos": [
                {
                    "people": [people[id_] | {"play": _mostly(on, duo["albums"], id_)} for id_ in duo["pair"]],
                    "qty_artists": duo["qty_artists"],
                    "qty_records": len(duo["albums"]),
                    "records": sorted((records[album] for album in duo["albums"]), key=by_year)[:QTY_COVERS],
                }
                for duo in shown
            ],
        }

    def pairs(self) -> list:
        """All duos in the order of their page, each as `duos` gives it, with the `names` of the two."""
        return keep("duos", self.file_db, self._read_duos)

    def _read_duos(self) -> list:
        albums = Albums(file_db=self.file_db)
        groups, members = albums.groups(), albums.as_one(albums.members())
        # Here an album goes by the pressing that was added first, as everywhere on the pages
        artists = {albums.first[album]: by for album, by in albums.leaders().items()}
        bands = {albums.first[album]: [members[one] for one in by if one in members] for album, by in albums.artists.items()}
        found = duos({album: who.keys() - groups for album, who in self._on_albums().items()}, artists, bands)
        people, _ = self._known({id_ for duo in found for id_ in duo["pair"]})
        return [duo | {"names": [people[id_]["name_artist"] for id_ in duo["pair"]]} for duo in found]

    def _on_albums(self) -> dict:
        """Per album who plays on it, each with their instruments."""
        found = defaultdict(lambda: defaultdict(set))
        for name, who in self.players().items():
            for id_artist, albums in who.items():
                for album in albums:
                    found[album][id_artist].add(name)
        return found


def _mostly(on: dict, albums: set, id_artist: int) -> dict:
    """The instrument that someone plays on the most of these albums, with its `name` and the `key` for the address."""
    qty = Counter(name for album in albums for name in on[album][id_artist])
    name = min(qty, key=lambda name: (-qty[name], name))
    return {"name": name, "key": key_of(name)}
