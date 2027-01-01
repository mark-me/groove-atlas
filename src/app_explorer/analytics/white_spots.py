"""The styles that the collection hardly has, while it has a lot of what is close to them."""

from collections import Counter, defaultdict

from app_explorer.discogs_extractor.albums import Albums
from app_explorer.missing import add_addresses, add_wanted, sql_missing, with_details
from app_explorer.names import plain_name
from db_operations import DBStorage

from .keep import keep

# A white spot is on so many albums at most, and so many that are missed have it at least
HARDLY, FEWEST_MISSED = 2, 2
# What is close is on this part of the albums at least, and on so many
LOT, LOT_LEAST = 0.01, 5
# A style is close when so many albums have both, and this part of all that have the one that is hardly there
BOTH, PART = 2, 1 / 3
# How many styles that are close are named, how many albums each spot has, and how many spots show at first and at most
QTY_NEAR, QTY_ALBUMS, QTY_SPOTS, MOST_SPOTS = 3, 3, 6, 24
# What Discogs lists as a style, and says nothing of how the music sounds
NO_SOUND = {
    "Audiobook", "Ballad", "Comedy", "Concert Film", "Dialogue", "Education", "Field Recording", "Holiday", "Instrumental", "Interview",
    "Monolog", "Music Video", "Novelty", "Parody", "Poetry", "Political", "Promotional", "Public Broadcast", "Radioplay", "Religious",
    "Score", "Sound Art", "Soundtrack", "Special Effects", "Speech", "Spoken Word", "Story", "Technical", "Theme", "Therapy",
}


class WhiteSpots(DBStorage):
    """Reads which styles are hardly there, by the styles of the albums there are and of those that are missed."""

    def find(self) -> list:
        """The white spots, those that are most clearly next to what there is a lot of first.

        Returns:
            list: Each with its `name`, on how many albums of the collection it is (`qty`), the styles `near` it,
                each with a `name` and a `qty`, and the `albums` to begin with, the best known first.
        """
        if not self.table_exists("album_styles"):
            return []
        having = Albums(file_db=self.file_db).styles
        missed = self._missed()
        sets = [styles - NO_SOUND for styles in (*having.values(), *(album["styles"] for album in missed.values()))]
        qty = Counter(style for styles in having.values() for style in styles)
        lot = max(LOT_LEAST, round(LOT * len(having)))
        on = defaultdict(list)
        for styles in sets:
            for style in styles:
                if qty[style] <= HARDLY:
                    on[style].append(styles)
        spots = []
        for name, some in on.items():
            both = Counter(other for styles in some for other in styles if qty[other] >= lot)
            near = [style for style, n in both.items() if n >= BOTH and n >= PART * len(some)]
            albums = [album for album in missed.values() if name in album["styles"]]
            if near and len(albums) >= FEWEST_MISSED:
                tied = sum(not styles.isdisjoint(near) for styles in some)
                near.sort(key=lambda style: (-both[style], -qty[style], style))
                # The 2 keeps a style that is there only a few times from being the clearest by chance
                spots.append((-tied / (len(some) + 2), name, near[:QTY_NEAR], albums))
        found, named = [], set()
        for _, name, near, albums in sorted(spots, key=lambda spot: spot[:2]):
            # An album of several spots is for the first
            left = _mixed([album for album in albums if (album["type"], album["id"]) not in named])[:QTY_ALBUMS]
            if left and len(found) < MOST_SPOTS:
                named |= {(album["type"], album["id"]) for album in left}
                found.append({"name": name, "qty": qty[name], "near": [{"name": style, "qty": qty[style]} for style in near], "albums": left})
        shown = [album for spot in found for album in spot["albums"]]
        add_addresses(shown, with_details(self))
        add_wanted(shown, self)
        return found

    def _missed(self) -> dict:
        """What is missed and has a style, by type and id, the best known first."""
        sql = f"""
            {sql_missing(self)}
            SELECT m.type, m.id, MAX(m.title) AS title, MIN(m.year) AS year, MAX(m.qty_has) AS qty_has,
                COALESCE(MAX(NULLIF(album.url_cover, '')), MAX(m.url_thumb)) AS url_cover,
                LIST(DISTINCT {{'id_artist': m.id_artist, 'name_artist': m.name_artist}}) AS artists,
                LIST(DISTINCT st.name_style) AS styles
            FROM missing m
            INNER JOIN album ON album.type = m.type AND album.id_album = m.id AND album.is_known
            INNER JOIN album_styles st ON st.type = m.type AND st.id_album = m.id AND st.name_style <> ''
            GROUP BY m.type, m.id ORDER BY MAX(m.qty_has) DESC, m.type, m.id
        """
        found = {}
        for row in self.read_sql(sql).to_dicts():
            row["styles"] = set(row["styles"])
            row["artists"].sort(key=lambda by: (plain_name(by["name_artist"]), by["id_artist"]))
            found[row["type"], row["id"]] = row
        return found


def _mixed(albums: list) -> list:
    """The best known of each artist first, then the next of each, so one artist does not fill a spot."""
    so_far, turn = Counter(), {}
    for album in albums:
        by = album["artists"][0]["id_artist"]
        turn[album["type"], album["id"]] = so_far[by]
        so_far[by] += 1
    return sorted(albums, key=lambda album: turn[album["type"], album["id"]])


def white_spots(file_db: str) -> list:
    """The white spots, as `WhiteSpots.find` gives them, kept as long as nothing changes."""
    return keep("spots", file_db, lambda: WhiteSpots(file_db=file_db).find())
