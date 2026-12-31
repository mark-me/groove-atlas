"""The queries behind the page of one record."""

from collections import defaultdict

from app_explorer.missing import SQL_ALBUM
from app_explorer.names import number_at_label, plain_name
from db_operations import DBStorage

from .artists import SQL_PICTURE, SQL_YEAR

# So many albums are named as close to one
QTY_CLOSE = 4


class Release(DBStorage):
    """Provides methods for accessing data about a specific release.

    This class interacts with the database to retrieve detailed information about
    a given music release, including its artists, videos, tracks, formats, labels,
    genres, and styles.
    """
    def __init__(self, id_release: int, file_db, schema="main"):
        """Initializes Release with database connection details and release ID.

        Args:
            id_release (int): The ID of the release.
            file_db: Path to the database file.
            schema (str, optional): The database schema to use. Defaults to "main".
        """
        super().__init__(file_db, schema)
        self.id_release = id_release

    def data(self) -> dict | None:
        """Retrieves comprehensive data for the release.

        This method retrieves all details associated with the release, including
        basic information, artists, videos, tracks, formats, labels, genres, and styles.

        Returns:
            dict | None: None when the release is not there, otherwise a dictionary containing the complete release data.
        """
        dict_release = self.release()
        if dict_release is None:
            return None
        dict_release.update(
            {
                "artists": self.artists(),
                "videos": self.videos(),
                "tracks": self.tracks(),
                "formats": self.formats(),
                "labels": self.labels(),
                "genres": self.genres(),
                "styles": self.styles(),
                **self.in_collection(),
            }
        )
        return dict_release

    def release(self) -> dict | None:
        """Retrieves basic information for the release.

        This method retrieves core details about the release, such as title, year,
        thumbnail URL, cover URL, and country, from the 'release' table.

        Returns:
            dict | None: None when the release is not there, otherwise a dictionary containing the basic release information.
        """
        sql = f"""
            SELECT
                r.id_release
                ,r.title
                ,r.url_thumbnail
                ,r.url_cover
                ,r.year
                ,r.country
            FROM collection.main.release r
            WHERE r.id_release = {self.id_release}
        """
        lst_release = self.read_sql(sql=sql).to_dicts()
        return lst_release[0] if lst_release else None

    def in_collection(self) -> dict:
        """What the collection and Discogs know of the release.

        Returns:
            dict: How many `copies` are in the collection and the day the first was `added`, the
                `year_music`, which is that of the first pressing, and how many people have it
                (`qty_has`) and want it (`qty_want`). What is not known is None.
        """
        sql = f"""
            SELECT
                (SELECT COUNT(DISTINCT id_instance) FROM collection_items WHERE id_release = :id) AS copies,
                (SELECT MIN(TRY_CAST(LEFT(date_added, 10) AS DATE)) FROM collection_items WHERE id_release = :id) AS added,
                (SELECT MAX(year) FROM {SQL_YEAR} WHERE id_release = :id) AS year_music,
                (SELECT ARG_MAX(qty_has, dt_loaded) FROM release_stats WHERE id_release = :id) AS qty_has,
                (SELECT ARG_MAX(qty_want, dt_loaded) FROM release_stats WHERE id_release = :id) AS qty_want
        """
        return self.read_sql(sql, id=self.id_release).to_dicts()[0]

    def pressings(self) -> list:
        """The pressings of this album in the collection, to go from one to another.

        Returns:
            list: By year, each with an `id_release` and the `name` that tells it apart. Empty when
                this is the only one.
        """
        sql = f"""
            SELECT ci.id_release, NULLIF(MAX(ci.year_released), 0) AS year,
                (SELECT LIST(DISTINCT name_format ORDER BY name_format) FROM release_formats WHERE id_release = ci.id_release) AS formats,
                (SELECT ARG_MIN({{'label': name_label, 'catno': catno}}, rowid) FROM release_labels WHERE id_release = ci.id_release) AS label
            FROM collection_items ci
            INNER JOIN {SQL_ALBUM} other ON other.id_release = ci.id_release
            INNER JOIN {SQL_ALBUM} this ON this.id_album = other.id_album
            WHERE this.id_release = :id
            GROUP BY ci.id_release ORDER BY year NULLS LAST, ci.id_release
        """
        found = self.read_sql(sql, id=self.id_release).to_dicts()
        if len(found) < 2:
            return []
        return [{"id_release": row["id_release"], "name": name} for row, name in zip(found, names_of(found), strict=True)]

    def close(self, records: dict, qty: int | None = QTY_CLOSE) -> list:
        """The albums of the collection that are closest to this one, with why.

        Args:
            records (dict): The records of the collection, as `Tuner.records` gives them.
            qty (int | None): How many at most. None for all that a load keeps: ten, and four from before v0.14.0.

        Returns:
            list: Those of the records that are close, the closest first, each with
                its `reasons`. Empty in a database from before a load found them.
        """
        if not self.table_exists("album_close"):
            return []
        sql = "SELECT id_release_other, people, styles, related FROM album_close WHERE id_release = :id ORDER BY place"
        return [
            records[other] | {"reasons": reasons(*why)}
            for other, *why in self.read_sql(sql, id=self.id_release).rows()
            if other in records
        ][:qty]

    def artists(self) -> list:
        """Retrieves artists associated with the release.

        This method retrieves information about artists involved in the release,
        including their ID, name, profile, image URL, and image dimensions.

        Returns:
            list: A list of dictionaries, where each dictionary represents an artist
                associated with the release.
        """
        sql = f"""
        SELECT
            ra.id_artist
            ,a.name_artist
            ,a.profile
            ,ai.url_image
            ,ai.url_image_150
            ,ai.width_image
        FROM collection.main.release_artists ra
        LEFT JOIN collection.main.artist a
            ON a.id_artist = ra.id_artist
        LEFT JOIN {SQL_PICTURE} ai
            ON ai.id_artist = a.id_artist
        WHERE ra.id_release = {self.id_release}
        """
        lst_artists = self.read_sql(sql=sql).to_dicts()
        return lst_artists

    def videos(self) -> list:
        """Retrieves videos associated with the release.

        This method retrieves video data for the release, including video URL and title.

        Returns:
            list: A list of dictionaries, where each dictionary represents a video
                associated with the release.
        """
        sql = f"""
            SELECT
                rv.url_video
                ,rv.title
            FROM release_videos rv
            WHERE id_release={self.id_release}"""
        lst_videos = self.read_sql(sql=sql).to_dicts()
        return lst_videos

    def tracks(self) -> list:
        """Retrieves tracks associated with the release.

        This method retrieves track information for the release, including track position, title, and duration.

        Returns:
            list: A list of dictionaries, where each dictionary represents a track
                associated with the release.
        """
        sql = f"""
            SELECT
                rt.position
                ,rt.title
                ,rt.duration
            FROM collection.main.release_tracks rt
            WHERE id_release={self.id_release}
            ORDER BY rt.rowid"""
        lst_tracks = self.read_sql(sql=sql).to_dicts()
        return lst_tracks

    def formats(self) -> list:
        """Retrieves formats associated with the release.

        This method retrieves the formats (e.g., Vinyl, CD) in which the release was issued,
        along with the quantity of each format.

        Returns:
            list: A list of dictionaries, where each dictionary represents a format and its quantity
                associated with the release.
        """
        sql = f"""
            SELECT
                rf.name_format
                ,rf.qty_format
            FROM collection.main.release_formats rf
            WHERE id_release={self.id_release}"""
        lst_formats = self.read_sql(sql=sql).to_dicts()
        return lst_formats

    def genres(self) -> list:
        """Retrieves genres associated with the release.

        This method retrieves the musical genres associated with the release.

        Returns:
            list: A list of dictionaries, where each dictionary represents a genre
                associated with the release.
        """
        sql = f"""
            SELECT
                rg.name_genre
            FROM collection.main.release_genres rg
            WHERE id_release={self.id_release}"""
        lst_genres = self.read_sql(sql=sql).to_dicts()
        return lst_genres

    def styles(self) -> list:
        """Retrieves styles associated with the release.

        This method retrieves the musical styles associated with the release.

        Returns:
            list: A list of dictionaries, where each dictionary represents a style
                associated with the release.
        """
        sql = f"""
            SELECT
                rs.name_style
            FROM collection.main.release_styles rs
            WHERE id_release={self.id_release}"""
        lst_styles = self.read_sql(sql=sql).to_dicts()
        return lst_styles

    def labels(self) -> list:
        """Retrieves labels associated with the release.

        This method retrieves the ids, names and catalogue numbers of the record labels associated with the release.

        Returns:
            list: A list of dictionaries, where each dictionary represents a label
                associated with the release.
        """
        sql = f"""
            SELECT
                rl.id_label
                ,rl.name_label
                ,rl.catno
            FROM collection.main.release_labels rl
            WHERE id_release={self.id_release}"""
        lst_labels = self.read_sql(sql=sql).to_dicts()
        return lst_labels


def names_of(pressings: list) -> list:
    """What to call each pressing of an album: its format and year, and where that is the same what does differ.

    Args:
        pressings (list): The pressings, each with its `formats`, `year` and `label`, which has a
            `label` and a `catno`. What is not known is None.
    """
    names = [
        # "All Media" is what Discogs calls all that is in a set
        " ".join([" + ".join(f for f in one["formats"] or [] if f and f != "All Media") or "Pressing", *([str(one["year"])] if one["year"] else [])])
        for one in pressings
    ]
    labels = [one["label"] or {} for one in pressings]
    for more in (
        [plain_name(label.get("label") or "") for label in labels],
        [number_at_label(label.get("catno")) or "" for label in labels],
        [f"no. {number}" for number, _ in enumerate(pressings, start=1)],
    ):
        differs = defaultdict(set)
        for name, extra in zip(names, more, strict=True):
            differs[name].add(extra)
        names = [f"{name} · {extra}" if len(differs[name]) > 1 and extra else name for name, extra in zip(names, more, strict=True)]
    return names


def reasons(people: list, styles: list, related: list) -> list:
    """Why two albums are close, as the page says it.

    Args:
        people (list): The names of who is on both.
        styles (list): The styles of both.
        related (list): One style of each that are family, empty when they share one.
    """
    reasons = []
    if people:
        reasons.append(f"Both with {_and(people)}")
    if styles:
        reasons.append(f"Both {_and(styles)}")
    if related:
        reasons.append(f"{related[0]} is close to {related[1]}")
    return reasons


def _and(names: list) -> str:
    return " and ".join(part for part in (", ".join(names[:-1]), names[-1]) if part)
