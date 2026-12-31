"""Where the artists of the collection come from, and where their records were pressed."""

from collections import Counter

from app_explorer.missing import SQL_ALBUM
from app_explorer.names import NOBODY, plain_name
from app_explorer.world import countries, country_of, project
from db_operations import DBStorage

# So many albums of an artist are named on the map; the rest are on their page
ALBUMS_NAMED = 3
# So many places are named on the page of a label, which needs so many artists of whom one is known
QTY_OF_LABEL, KNOWN_OF_LABEL = 8, 2


class Places(DBStorage):
    """Reads the places that a load got from Wikidata."""

    def are_there(self) -> bool:
        """Whether a load has asked for them."""
        return self.table_exists("artist_place") and self.read_sql("SELECT COUNT(*) FROM artist_place").item() > 0

    def of_artist(self, id_artist: int) -> dict | None:
        """Where one artist comes from.

        Args:
            id_artist (int): The id of the artist.

        Returns:
            dict | None: `how`, which is `born` or `formed`, `id_place` and the `name` of the place. None
                when that is not known.
        """
        if not self.are_there():
            return None
        found = self.read_sql(
            "SELECT how, id_place, name_place AS name FROM artist_place WHERE id_artist = :id AND id_place IS NOT NULL", id=id_artist
        ).to_dicts()
        return found[0] if found else None

    def of_label(self, label: dict) -> dict | None:
        """Where the artists of a label come from.

        Args:
            label (dict): The label, as `Labels.label` gives it: with its `albums`, and the names of its `artists` by id.

        Returns:
            dict | None: The `places`, that with the most artists first, each with its `id_place`, which is None
                when only the country is known, its `name`, its `country` and the names of its `artists`; how
                many artists are from other places (`qty_elsewhere`), and of how many nothing is known
                (`qty_unknown`). None with one album, or when it is known of fewer than two.
        """
        artists = label["artists"]
        if len(label["albums"]) == 1 or not artists or not self.are_there():
            return None
        sql = f"SELECT id_artist, id_place, name_place, country FROM artist_place WHERE id_artist IN ({', '.join(map(str, artists))})"
        places = {}
        for row in self.read_sql(sql).to_dicts():
            country = name_of(_known(row["country"]))
            if not row["id_place"] and not country:
                continue
            place = places.setdefault(row["id_place"] or country, {
                "id_place": row["id_place"], "name": row["name_place"] or country, "country": country, "artists": [],
            })  # fmt: skip
            place["artists"].append(artists[row["id_artist"]])
        qty_known = sum(len(place["artists"]) for place in places.values())
        if qty_known < KNOWN_OF_LABEL:
            return None
        for place in places.values():
            place["artists"].sort(key=str.casefold)
        ordered = sorted(places.values(), key=lambda place: (-len(place["artists"]), place["name"], place["id_place"] or ""))
        return {
            "places": ordered[:QTY_OF_LABEL],
            "qty_elsewhere": sum(len(place["artists"]) for place in ordered[QTY_OF_LABEL:]),
            "qty_unknown": len(artists) - qty_known,
        }

    def all(self) -> dict:
        """The map, and who is not on it.

        Returns:
            dict: The `places`, those with the most artists first, each with its `id`, `name`, the `code` and
                name of its `country`, where it is (`x`, `y`) and its `artists`, with the most albums
                first; `by_country`, the same
                places per country, that with the most artists first; `only_country`, the artists of whom
                no more is known, per country; `unknown`, those of whom nothing is; `pressed`, the number
                of records per country that they were pressed in; and `qty_vague`, how many have no
                single country. An artist has an `id`, a `name`, `how`, `qty` of albums, some of those
                in `albums`, and per country the ids of their records that were `pressed` there, with an
                empty code for those without a single country.
        """
        artists = self._artists()
        places, only, unknown = {}, {}, []
        sql = "SELECT id_artist, how, id_place, name_place, country, longitude, latitude FROM artist_place"
        known = {row["id_artist"]: row for row in self.read_sql(sql).to_dicts()}
        for id_artist, artist in artists.items():
            row = known.get(id_artist, {})
            code = _known(row.get("country"))
            if row.get("id_place"):
                x, y = project(row["longitude"], row["latitude"])
                place = places.setdefault(row["id_place"], {
                    "id": row["id_place"], "name": row["name_place"], "code": code, "country": name_of(code),
                    "x": x, "y": y, "artists": [],
                })  # fmt: skip
                place["artists"].append(artist | {"how": row["how"]})
            elif code:
                only.setdefault(name_of(code), []).append(artist)
            else:
                unknown.append(artist)
        for place in places.values():
            place["artists"].sort(key=lambda artist: -artist["qty"])
        ordered = sorted(places.values(), key=lambda place: (-len(place["artists"]), place["name"]))
        by_country = {}
        for place in ordered:
            by_country.setdefault(place["country"] or "Country not known", []).append(place)
        pressed = Counter(country_of(name) for name in self.read_sql(
            "SELECT country FROM release WHERE id_release IN (SELECT id_release FROM collection_items)"
        )["country"].to_list())  # fmt: skip
        return {
            "places": ordered,
            "by_country": sorted(by_country.items(), key=lambda one: (-sum(len(place["artists"]) for place in one[1]), one[0])),
            "only_country": sorted(only.items(), key=lambda one: (-len(one[1]), one[0])),
            "unknown": unknown,
            "qty_vague": pressed.pop(None, 0),
            "pressed": dict(pressed),
        }

    def _artists(self) -> dict:
        """The artists with a record in the collection, by name, with their albums and where those were pressed."""
        sql = f"""
            SELECT DISTINCT a.id_artist, a.name_artist, album.id_album, r.id_release, r.title, r.year, r.country
            FROM release_artists ra
            INNER JOIN artist a ON a.id_artist = ra.id_artist
            INNER JOIN {SQL_ALBUM} album ON album.id_release = ra.id_release
            INNER JOIN release r ON r.id_release = ra.id_release
            WHERE ra.id_artist NOT IN {NOBODY}
            ORDER BY lower(a.name_artist), a.id_artist, NULLIF(r.year, 0) NULLS LAST, r.title, r.id_release
        """
        found, albums = {}, {}
        for id_artist, name, id_album, id_release, title, _, country in self.read_sql(sql).iter_rows():
            artist = found.setdefault(id_artist, {"id": id_artist, "name": plain_name(name), "pressed": {}})
            albums.setdefault(id_artist, {}).setdefault(id_album, {"id": id_release, "title": title})
            artist["pressed"].setdefault(country_of(country) or "", []).append(id_release)
        return {
            id_artist: artist | {"qty": len(albums[id_artist]), "albums": list(albums[id_artist].values())[:ALBUMS_NAMED]}
            for id_artist, artist in found.items()
        }


def name_of(code: str | None) -> str | None:
    """The name of a country by its code."""
    return countries()[code]["name"] if code else None


def _known(code: str | None) -> str | None:
    """The code of a country, None when it is not one of now."""
    return code if code in countries() else None
