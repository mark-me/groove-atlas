"""In the shop: whether you have a record, and which albums you look for."""

from collections import defaultdict
from threading import Lock

import polars as pl

from app_explorer.hidden import hidden_keys
from app_explorer.missing import SQL_OWNED, SQL_PRESSINGS, add_addresses, add_wanted, qty_albums_by_artist, sql_missing, with_details
from app_explorer.names import NOBODY, plain_name
from app_explorer.shopping import ShoppingError, load_shopping
from db_operations import DBStorage

from .keep import keep
from .people import People
from .tuner import Tuner

# Of what you have so many are shown when there is something you miss too. The others are behind a line to open, up to the most
QTY_HAVE, QTY_HAVE_ALONE, QTY_HAVE_MOST = 3, 12, 100
QTY_MISS = 12
MOST_REASONS = 2
# The last word of a name that is not the last name
AFTER_A_NAME = {"jr", "sr", "ii", "iii", "iv"}
# What is not below a letter: names that begin with something else first, and these two last
NO_LETTER, VARIOUS, UNKNOWN = "#", "Various", "Artist not known"

# Each letter that is typed asks again. The first after a load would all make what is searched, which takes much memory
_making = Lock()


def fold(texts: pl.Series) -> pl.Series:
    """Texts as they are compared: without capitals, accents and signs, as nobody types those on a phone."""
    letters = texts.fill_null("").str.to_lowercase().str.normalize("NFKD").str.replace_all(r"\p{M}", "")
    # "J.J." is "jj" and "Don't" is "dont", while "AC/DC" is two words
    words = letters.str.replace_all(r"[.'’‘`´]", "").str.replace_all("&", " and ", literal=True)
    words = words.str.replace_all(r"[^\p{L}\p{N}]+", " ").str.strip_chars()
    # A name can be only signs, such as "!!!"
    return words.zip_with(words != "", letters.str.strip_chars())


def folded(texts: list) -> dict:
    """The same for a list: by each text what it is compared as. One at a time would take much longer."""
    texts = list(dict.fromkeys(texts))
    return dict(zip(texts, fold(pl.Series(texts, dtype=pl.String)), strict=True))


def in_the_bins(name: str, is_group: bool, in_letters: str) -> tuple[str, str]:
    """Where a shop has an artist.

    Args:
        name (str): The name, as it is shown. Empty when it is not known.
        is_group (bool): Whether Discogs has members of it.
        in_letters (str): The name as `fold` gives it.

    Returns:
        tuple[str, str]: What is on the card of the bin, a letter for most, and what to sort by in it.
    """
    if not name or name in ("?", "Unknown artist"):
        return UNKNOWN, ""
    if name == VARIOUS:
        return VARIOUS, ""
    words = in_letters.split()
    if words[0] == "the" and len(words) > 1:
        # Nobody is called that, so it is a group, also when Discogs has no members of it
        words = words[1:]
    elif not is_group:
        last = len(words) - 1
        while last > 0 and words[last] in AFTER_A_NAME:
            last -= 1
        words = [words[last], *words[:last], *words[last + 1 :]]
    letter = words[0][0].upper()
    return letter if letter.isalpha() else NO_LETTER, " ".join(words)


def _place(card: str) -> tuple:
    """The order of the bins."""
    return {NO_LETTER: 0, VARIOUS: 2, UNKNOWN: 3}.get(card, 1), card


class Shop(DBStorage):
    """Reads what you have, what you miss and what you look for."""

    def everything(self) -> dict:
        """All there is to find, in the way that it is searched.

        Returns:
            dict: What you `have`, in the order of the title, what you `miss` as a table, and on how many
                albums each artist is (`qty_albums`).
        """
        pressings = defaultdict(list)
        sql = f"""
            SELECT pressing.id_first, pressing.id_release, r.year, r.country, f.formats
            FROM {SQL_PRESSINGS} pressing
            LEFT JOIN release r ON r.id_release = pressing.id_release
            LEFT JOIN (
                SELECT id_release, STRING_AGG(DISTINCT name_format, ', ' ORDER BY name_format) AS formats
                FROM release_formats GROUP BY id_release
            ) f ON f.id_release = pressing.id_release
            ORDER BY r.year NULLS LAST, pressing.id_release
        """
        for id_first, _, year, country, formats in self.read_sql(sql).iter_rows():
            about = " · ".join(str(part) for part in (year, country, formats) if part)
            if about:
                pressings[id_first].append(about)
        have, names_owned = [], set()
        records = Tuner(file_db=self.file_db).records().values()
        by = {record["id_release"]: ", ".join(one["name"] for one in record["artists"]) for record in records}
        short = folded([*by.values(), *(title for record in records for title in record["titles"])])
        for record in records:
            titles = {short[title] for title in record["titles"]}
            names_owned |= {(one["id_artist"], title) for one in record["artists"] if one["has_page"] for title in titles}
            have.append({
                "id_release": record["id_release"], "title": record["title"], "year": record["year"],
                "url_cover": record["url_cover"], "by": by[record["id_release"]],
                "pressings": pressings[record["id_release"]], "titles": titles,
                "by_folded": short[by[record["id_release"]]],
            })
        return {"have": have, "miss": self._missed(names_owned), "qty_albums": qty_albums_by_artist(self)}

    def _missed(self, names_owned: set) -> pl.DataFrame:
        """What you miss, each album once, with whether you have one `is_by_name` by the same artist."""
        # What is hidden is in it, as it is asked for by name. The names are few, and each is on many albums
        rows = self.read_sql(f"""
            {sql_missing(self, with_hidden=True)}
            SELECT type, id, id_artist, title, year, url_thumb, qty_has FROM missing
        """)
        names = self.read_sql("SELECT DISTINCT ON (id_artist) id_artist, name_artist FROM artist").with_columns(
            pl.col("name_artist").map_elements(plain_name, return_dtype=pl.String, skip_nulls=False).alias("name")
        )
        names = names.with_columns(fold(names["name"]).alias("name_folded"))
        owned = pl.DataFrame(list(names_owned), schema={"id_artist": pl.Int64, "title_folded": pl.String}, orient="row").with_columns(is_owned=True)
        rows = rows.with_columns(fold(rows["title"]).alias("title_folded")).join(names, on="id_artist")
        rows = rows.join(owned, on=["id_artist", "title_folded"], how="left").sort("name_artist", "id_artist")
        return rows.group_by("type", "id", maintain_order=True).agg(
            pl.col("title", "title_folded", "year", "url_thumb", "qty_has").first(),
            pl.col("id_artist").alias("ids"),
            pl.col("name").str.join(", ").alias("by"),
            pl.col("name_folded").str.join(" ").alias("by_folded"),
            pl.col("is_owned").any().alias("is_by_name"),
        )

    def find(self, text: str) -> dict | None:
        """Whether you have what is asked for.

        Args:
            text (str): Words of the title, of the artist or of both.

        Returns:
            dict | None: The `text`, what you `have` and what you `miss`, the best match first, and how
                many there are in all (`qty_have` and `qty_miss`). Of what you have, `have_more` is what
                is not shown at once. What you miss has whether it
                `is_hidden`, whether you have one `is_by_name`, and its `reasons`. None without a text.
        """
        text = text.strip()
        asked = folded([text])[text]
        if not asked:
            return None
        words = asked.split()
        with _making:
            all_of_it = keep("shop", self.file_db, self.everything)

        def rank(titles: set, by: str) -> int:
            if all(word in by for word in words):
                return 0
            return min(0 if title == asked else 1 if title.startswith(asked) else 2 if f" {asked}" in title else 3 for title in titles)

        have = [
            record for record in all_of_it["have"]
            if any(all(word in title or word in record["by_folded"] for word in words) for title in record["titles"])
        ]
        have.sort(key=lambda record: rank(record["titles"], record["by_folded"]))
        title, by = pl.col("title_folded"), pl.col("by_folded")
        fits, all_by = pl.lit(True), pl.lit(True)
        for word in words:
            in_title, in_by = title.str.contains(word, literal=True), by.str.contains(word, literal=True)
            fits, all_by = fits & (in_title | in_by), all_by & in_by
        place = (
            pl.when(all_by | (title == asked)).then(0)
            .when(title.str.starts_with(asked)).then(1)
            .when(title.str.contains(f" {asked}", literal=True)).then(2).otherwise(3)
        )
        found = all_of_it["miss"].filter(fits)
        shown = found.sort(
            [pl.col("is_by_name"), place, pl.col("qty_has"), pl.col("type"), pl.col("id")],
            descending=[False, False, True, False, False],
        ).head(QTY_MISS).to_dicts()
        self._add_answers(shown, all_of_it["qty_albums"])
        at_once = QTY_HAVE if shown else QTY_HAVE_ALONE
        return {
            "text": text, "have": have[:at_once], "have_more": have[at_once:QTY_HAVE_MOST], "qty_have": len(have),
            "miss": shown, "qty_miss": len(found),
        }

    def _add_answers(self, albums: list, qty_albums: dict) -> None:
        """Adds to albums that are missing where they open, whether they are hidden, and why they would suit you."""
        details, hidden = with_details(self), hidden_keys(self.file_db)
        add_addresses(albums, details)
        add_wanted(albums, self)
        known = {(album["type"], album["id"]): album["ids"] for album in albums if album["album"]}
        people = People(file_db=self.file_db).on_albums(known)
        for album in albums:
            key = album["type"], album["id"]
            album["is_hidden"] = key in hidden
            reasons = []
            if album["is_wanted"]:
                reasons.append({"kind": "wanted"})
            if key in people:
                reasons.append({"kind": "person", "person": people[key][0]})
            most = max(album["ids"], key=lambda id_: qty_albums.get(id_, 0))
            reasons.append({"kind": "records", "qty": qty_albums.get(most, 0), "is_one": len(album["ids"]) == 1})
            album["reasons"] = reasons[:MOST_REASONS]

    def to_look_for(self, only_mine: bool = False) -> dict:
        """The shopping list: what you chose, and what is on your wantlist at Discogs.

        What you have by now is not in it, and neither is what you chose "Not for me" for.

        Args:
            only_mine (bool): Whether to leave out what is only on the wantlist.

        Returns:
            dict: The `bins` in the order of a shop, each with a `card` and its `albums`; how many are
                shown (`qty`), how many you chose (`qty_mine`) and how many are only on the wantlist
                (`qty_wanted`); and what is `wrong` with the file, None when nothing is.
        """
        wrong, mine = None, []
        try:
            mine = load_shopping(self.file_db)
        except ShoppingError as e:
            wrong = str(e)
        albums = {(one["type"], one["id"]): one | {"is_mine": True, "is_wanted": False} for one in mine}
        for want in self._wants():
            albums.setdefault((want["type"], want["id"]), want | {"is_mine": False})["is_wanted"] = True
        gone = hidden_keys(self.file_db) | set(self.read_sql(f"WITH {SQL_OWNED} SELECT type, id FROM owned_once").iter_rows())
        albums = {key: album for key, album in albums.items() if key not in gone}
        qty_mine = sum(album["is_mine"] for album in albums.values())
        qty_wanted = len(albums) - qty_mine
        if only_mine:
            albums = {key: album for key, album in albums.items() if album["is_mine"]}
        self._add_details(albums)
        short = folded([text for album in albums.values() for text in (album["first"], album["title"])])
        bins = defaultdict(list)
        for album in albums.values():
            card, album["sort"] = in_the_bins(album["first"], album["is_group"], short[album["first"]])
            bins[card].append(album)
        return {
            "bins": [
                {"card": card, "albums": sorted(bins[card], key=lambda one: (one["sort"], one["year"] or 9999, short[one["title"]], one["id"]))}
                for card in sorted(bins, key=_place)
            ],
            "qty": len(albums), "qty_mine": qty_mine, "qty_wanted": qty_wanted, "wrong": wrong,
        }

    def _wants(self) -> list:
        """The albums on the wantlist, each once however many versions of it are."""
        if not self.table_exists("wantlist"):
            return []
        # A database from before the app kept these does not have them
        name, year, thumb = (
            f"MAX({column})" if self.column_exists("wantlist", column) else "NULL" for column in ("name_artist", "year", "url_thumb")
        )
        sql = f"""
            SELECT CASE WHEN id_master > 0 THEN 'master' ELSE 'release' END AS type,
                CASE WHEN id_master > 0 THEN id_master ELSE id_release END AS id,
                MAX(title) AS title, {name} AS by, {year} AS year_version, {thumb} AS url_thumb
            FROM wantlist GROUP BY 1, 2
        """
        return self.read_sql(sql).to_dicts()

    def _add_details(self, albums: dict) -> None:
        """Adds what the lists of your artists and labels have of albums, by type and id."""
        keys = ", ".join(f"('{type_album}', {int(id_album)})" for type_album, id_album in albums) or "('', 0)"
        is_group = "a.is_group = 1" if self.column_exists("artist", "is_group") else "false"
        sql = f"""
            SELECT am.type, am.id_master AS id, MAX(am.title) AS title, MIN(NULLIF(am.year, 0)) AS year, MAX(NULLIF(am.url_thumb, '')) AS url_thumb,
                LIST(DISTINCT {{'name': a.name_artist, 'is_group': COALESCE({is_group}, false)}})
                    FILTER (am.role = 'Main' AND a.name_artist IS NOT NULL AND a.id_artist NOT IN {NOBODY}) AS artists
            FROM artist_masters am LEFT JOIN artist a ON a.id_artist = am.id_artist
            WHERE (am.type, am.id_master) IN ({keys}) GROUP BY 1, 2
        """
        known = {(row["type"], row["id"]): row for row in self.read_sql(sql).iter_rows(named=True)}
        add_addresses(list(albums.values()), with_details(self))
        for key, album in albums.items():
            row = known.get(key, {})
            artists = sorted(row.get("artists") or [], key=lambda one: one["name"])
            album["title"] = row.get("title") or album["title"] or "?"
            # The year of a version is that of a pressing
            album["year"] = row.get("year") or (album.get("year_version") if album["type"] == "release" else None)
            album["url_thumb"] = row.get("url_thumb") or album.get("url_thumb")
            if artists:
                album["by"] = ", ".join(plain_name(one["name"]) for one in artists)
            # Of who it is by the app may know no more than the text
            album["first"] = plain_name(artists[0]["name"]) if artists else (album["by"] or "").split(", ")[0]
            album["is_group"] = bool(artists) and artists[0]["is_group"]
