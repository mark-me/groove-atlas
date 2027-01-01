"""Derives the stars of the explorer: every artist with an album that one of yours is on."""

import numpy as np
import polars as pl
from sqlalchemy import Connection, text

from app_explorer.missing import SQL_ALBUM, SQL_STAR_ALBUM
from app_explorer.names import NOBODY
from app_explorer.roles import plays
from db_operations import DBStorage

from .star_places import ALONE, Lit, Ties, places_of_dark, places_of_lit

# Names that stand for nobody in particular, as an album by others comes with a name and without a number
NO_NAMES = ("various", "various artists", "unknown artist", "artist unknown", "unknown", "no artist", "?")
# What the role of a list of Discogs makes of someone on an album by others. Any other role is a credit
KINDS = {"Appearance": "credit", "TrackAppearance": "track", "Producer": "producer", "Co-producer": "producer", "Remix": "remix", "Mixed by": "mix"}
# The year of an artist of whom no year is known: that of no time in particular, in the middle of the height
YEAR_UNKNOWN = 1980
# The albums are made so many at a time. All at once took 2.5 GB of memory, which a small server does not have
AT_ONCE = 50_000

# A name as it is shown: without the number of a namesake, and the * that Discogs puts behind a variation
SQL_PLAIN = r"TRIM(RTRIM(REGEXP_REPLACE(COALESCE({name}, '?'), ' \(\d+\)', '', 'g'), '*'))"
# The number of a star follows from its name, so it is the same after each load. JavaScript can hold 52 bits
SQL_NUMBER = "('0x' || LEFT(MD5(LOWER({name})), 13))::BIGINT"


def plain(name: str) -> str:
    """The SQL for a name as it is shown.

    Args:
        name (str): The column with the name as Discogs has it.
    """
    return SQL_PLAIN.format(name=name)


def number(name: str) -> str:
    """The SQL for the number of the star with a name.

    Args:
        name (str): The column with the name.
    """
    return SQL_NUMBER.format(name=name)


class DeriveStars(DBStorage):
    """Derives the stars of the explorer, their albums, and who is on those.

    It reads what the load has stored already. The load works in a copy of the last database, so the last places are
    in there, and a star that has one keeps it.
    """

    def __init__(self, file_db: str) -> None:
        """Initializes DeriveStars with database information.

        Args:
            file_db (str): The path to the database file.
        """
        super().__init__(file_db)

    def process(self) -> None:
        """Makes the tables star, star_person, star_album and star_tie, all of them or nothing."""
        with self.engine.begin() as con:
            had = self._last(con)
            self._yours(con)
            self._albums(con)
            self._ties(con)
            self._stars(con, had)
            for name_table in ("star_last", "star_plays"):
                con.execute(text(f"DROP TABLE IF EXISTS {name_table}"))

    def _last(self, con: Connection) -> bool:
        """Keeps what the last load made, and tells whether there was any."""
        had = self.table_exists("star") and self.table_exists("star_person")
        if had:
            con.execute(text("CREATE TEMP TABLE star_last AS SELECT s.id_star, s.x, s.y, s.z, p.id_artist FROM star s LEFT JOIN star_person p USING (id_star)"))
        for name_table in ("star", "star_person", "star_album", "star_tie"):
            con.execute(text(f"DROP TABLE IF EXISTS {name_table}"))
        return had

    def _yours(self, con: Connection) -> None:
        """Makes star_person: who can be on an album, and which star is their own. Of who only plays on records of yours that is none."""
        had = con.execute(text("SELECT COUNT(*) FROM duckdb_tables() WHERE table_name = 'star_last'")).scalar()
        was = "a.id_artist IN (SELECT id_artist FROM star_last l WHERE l.id_star = {number})" if had else "false"
        name = plain("a.name_artist")
        con.execute(text(f"""
            CREATE TABLE star_person AS
            WITH yours AS (
                SELECT a.id_artist, {name} AS name, a.name_artist, a.qty_collection_items AS qty_own,
                    -- Of two with one name the star goes to who had it, and the other has the name with its number
                    ROW_NUMBER() OVER (PARTITION BY LOWER({name}) ORDER BY {was.format(number=number(name))} DESC, a.id_artist) AS nth
                FROM artist a WHERE a.id_artist NOT IN {NOBODY}
            ), players AS (
                SELECT id_artist, MIN({plain('name_artist')}) AS name
                FROM (SELECT id_artist, name_artist FROM release_credits UNION ALL SELECT id_artist, name_artist FROM release_track_artists)
                WHERE id_artist NOT IN {NOBODY} GROUP BY id_artist
            )
            SELECT id_artist, IF(nth = 1, name, name_artist) AS name, {number("IF(nth = 1, name, name || '#' || id_artist)")} AS id_star, qty_own FROM yours
            UNION ALL
            SELECT id_artist, name, NULL, 0 FROM players WHERE id_artist NOT IN (SELECT id_artist FROM yours)
            ORDER BY id_artist
        """))

    def _albums(self, con: Connection) -> None:
        """Makes star_album: each album at the star of the first artist it is by, with whether it is yours. In parts, in the order of the ids."""
        con.execute(text("""
            CREATE TABLE star_album (type VARCHAR, id_album BIGINT, id_star BIGINT, name_star VARCHAR, title VARCHAR, year BIGINT, url_thumb VARCHAR, qty_has BIGINT, is_own BOOLEAN)
        """))
        for type_album in ("master", "release"):
            # The first album of each part, in the order of their ids
            sql = f"""
                SELECT id_master FROM (SELECT DISTINCT id_master FROM artist_masters WHERE type = :type)
                QUALIFY ROW_NUMBER() OVER (ORDER BY id_master) % {AT_ONCE} = 0 ORDER BY id_master
            """
            starts = [0, *con.execute(text(sql), {"type": type_album}).scalars(), 2**62]
            for start, end in zip(starts, starts[1:], strict=False):
                self._some_albums(con, {"type": type_album, "start": start, "end": end})

    def _some_albums(self, con: Connection, part: dict) -> None:
        """Adds the albums of one `type` with an id from `start` until `end` to star_album."""
        names = ", ".join(f"'{name}'" for name in NO_NAMES)
        # Always the smallest of what differs, and never just any: two loads have to give the same
        con.execute(text(f"""
            INSERT INTO star_album
            WITH list AS (
                SELECT am.id_artist, am.type, am.id_master AS id_album, am.role, MIN(am.title) AS title, MIN(am.name_artist) AS name_artist,
                    MAX(am.year) AS year, MIN(NULLIF(am.url_thumb, '')) AS url_thumb, MAX(COALESCE(am.qty_has, 0)) AS qty_has
                FROM artist_masters am INNER JOIN star_person p ON p.id_artist = am.id_artist AND p.id_star IS NOT NULL
                WHERE am.role != 'UnofficialRelease' AND am.type = :type AND am.id_master >= :start AND am.id_master < :end GROUP BY ALL
            ), own_release AS (
                SELECT id_release, one.type, one.id_album, ci.title, COALESCE(NULLIF(ci.url_cover, ''), ci.url_thumbnail) AS url_thumb,
                    NULLIF(ci.year_released, 0) AS year, ci.date_added
                FROM collection_items ci INNER JOIN {SQL_STAR_ALBUM} one USING (id_release)
                WHERE one.type = :type AND one.id_album >= :start AND one.id_album < :end
            ), own AS (
                SELECT o.type, o.id_album, ARG_MIN(p.id_star, (o.date_added, o.id_release, ra.rowid)) AS id_star,
                    ARG_MIN(o.title, (o.date_added, o.id_release)) AS title, ARG_MIN(o.url_thumb, (o.date_added, o.id_release)) AS url_thumb,
                    ARG_MIN(o.year, (o.date_added, o.id_release)) AS year
                FROM own_release o INNER JOIN release_artists ra ON ra.id_release = o.id_release
                INNER JOIN star_person p ON p.id_artist = ra.id_artist AND p.id_star IS NOT NULL
                GROUP BY o.type, o.id_album
            ), by_name AS (
                SELECT l.*, {plain('l.name_artist')} AS name, p.id_star AS id_star_own
                FROM list l INNER JOIN star_person p ON p.id_artist = l.id_artist
            ), listed AS (
                SELECT b.type, b.id_album, b.title, b.year, b.url_thumb, b.qty_has,
                    IF(b.role = 'Main', NULL, b.name) AS name,
                    IF(b.role = 'Main', b.id_star_own, COALESCE(yours.id_star, {number('b.name')})) AS id_star
                FROM by_name b LEFT JOIN star_person yours ON yours.id_star = {number('b.name')}
                WHERE b.role = 'Main' OR LOWER(b.name) NOT IN ({names})
                -- By one of yours, before by someone with a name only
                QUALIFY ROW_NUMBER() OVER (PARTITION BY b.type, b.id_album ORDER BY b.role != 'Main', b.id_artist, b.name_artist, b.role) = 1
            )
            SELECT COALESCE(l.type, own.type) AS type, COALESCE(l.id_album, own.id_album) AS id_album, COALESCE(own.id_star, l.id_star) AS id_star,
                IF(own.id_star IS NULL, l.name, NULL) AS name_star, COALESCE(own.title, l.title) AS title,
                -- The year of a pressing is later than that of the album
                LEAST(own.year, NULLIF(l.year, 0)) AS year, COALESCE(own.url_thumb, l.url_thumb) AS url_thumb,
                COALESCE(l.qty_has, 0) AS qty_has, own.id_star IS NOT NULL AS is_own
            FROM listed l FULL JOIN own ON own.type = l.type AND own.id_album = l.id_album
            ORDER BY type, id_album
        """), part)

    def _ties(self, con: Connection) -> None:
        """Makes star_tie: who is on an album at the star of someone else, and as what. Who plays on it is that, whatever else they did."""
        roles = con.execute(text("SELECT role FROM release_credits UNION SELECT role FROM release_track_artists")).scalars().all()
        con.execute(text("CREATE TEMP TABLE star_plays (role VARCHAR)"))
        if playing := [{"role": role} for role in sorted(filter(None, roles)) if plays(role)]:
            con.execute(text("INSERT INTO star_plays VALUES (:role)"), playing)
        kinds = " ".join(f"WHEN '{role}' THEN '{kind}'" for role, kind in KINDS.items())
        con.execute(text(f"""
            CREATE TABLE star_tie AS
            WITH credit AS (
                SELECT id_release, id_artist, role FROM release_credits UNION SELECT id_release, id_artist, role FROM release_track_artists
            ), tie AS (
                SELECT one.type, one.id_album, c.id_artist, 'plays' AS kind, 0 AS nth
                FROM credit c INNER JOIN star_plays USING (role) INNER JOIN {SQL_STAR_ALBUM} one USING (id_release)
                UNION ALL
                SELECT type, id_master, id_artist, CASE role {kinds} ELSE 'credit' END, 1 FROM artist_masters WHERE role NOT IN ('Main', 'UnofficialRelease')
            )
            SELECT t.type, t.id_album, t.id_artist, ARG_MIN(t.kind, (t.nth, t.kind)) AS kind
            FROM tie t INNER JOIN star_album a USING (type, id_album) INNER JOIN star_person p ON p.id_artist = t.id_artist
            WHERE p.id_star IS DISTINCT FROM a.id_star
            GROUP BY ALL ORDER BY t.type, t.id_album, t.id_artist
        """))

    def _stars(self, con: Connection, had: bool) -> None:
        """Makes star: what each artist is called, what it is like, and where it is."""
        def read(sql: str) -> pl.DataFrame:
            return pl.read_database(text(sql), connection=con, infer_schema_length=None)

        # The early quarter of the years: reissues are always later, and by the middle Miles Davis would be of 1995
        about = """
            SELECT id_star, QUANTILE_DISC(year, 0.25) FILTER (year > 1900) AS year, MAX(qty_has) AS qty_has
            FROM star_album WHERE is_own OR id_star NOT IN (SELECT id_star FROM star_person WHERE id_star IS NOT NULL) GROUP BY id_star
        """
        lit = read(f"""
            WITH about AS ({about}), genre AS (
                SELECT ra.id_artist, rg.name_genre FROM release_genres rg INNER JOIN release_artists ra ON ra.id_release = rg.id_release
                GROUP BY ra.id_artist, rg.name_genre QUALIFY ROW_NUMBER() OVER (PARTITION BY ra.id_artist ORDER BY COUNT(*) DESC, rg.name_genre) = 1
            ), galaxy AS (
                SELECT ra.id_artist, ap.id_galaxy FROM album_place ap INNER JOIN {SQL_ALBUM} one ON one.id_album = ap.id_album
                INNER JOIN release_artists ra ON ra.id_release = one.id_release WHERE ap.id_galaxy IS NOT NULL
                GROUP BY ra.id_artist, ap.id_galaxy
                QUALIFY ROW_NUMBER() OVER (PARTITION BY ra.id_artist ORDER BY COUNT(DISTINCT ap.id_album) DESC, ap.id_galaxy) = 1
            )
            SELECT p.id_star, p.name, p.qty_own, about.year, COALESCE(about.qty_has, 0) AS qty_has, genre.name_genre AS genre, galaxy.id_galaxy
            FROM star_person p LEFT JOIN about ON about.id_star = p.id_star LEFT JOIN genre ON genre.id_artist = p.id_artist
            LEFT JOIN galaxy ON galaxy.id_artist = p.id_artist
            WHERE p.id_star IS NOT NULL ORDER BY p.id_star
        """)
        dark = read(f"""
            WITH about AS ({about})
            SELECT a.id_star, MIN(a.name_star) AS name, ANY_VALUE(about.year) AS year, ANY_VALUE(about.qty_has) AS qty_has
            FROM star_album a INNER JOIN about ON about.id_star = a.id_star
            WHERE a.id_star NOT IN (SELECT id_star FROM star_person WHERE id_star IS NOT NULL) GROUP BY a.id_star ORDER BY a.id_star
        """)
        ties = read("""
            SELECT a.id_star, p.id_star AS id_lit, COUNT(*) AS qty
            FROM star_tie t INNER JOIN star_album a USING (type, id_album) INNER JOIN star_person p ON p.id_artist = t.id_artist
            WHERE p.id_star IS NOT NULL AND a.id_star NOT IN (SELECT id_star FROM star_person WHERE id_star IS NOT NULL)
            GROUP BY ALL ORDER BY a.id_star, p.id_star
        """)
        lines = read("SELECT id_galaxy_1, id_galaxy_2, MAX(qty_ties) AS qty FROM galaxy_line GROUP BY ALL").rows()
        stars = _placed(lit, dark, ties, {pair: qty for one, other, qty in lines for pair in ((one, other), (other, one))})
        if had:
            last = read("SELECT DISTINCT id_star, x AS x_last, y AS y_last, z AS z_last FROM star_last")
            stars = stars.join(last, on="id_star", how="left", maintain_order="left").with_columns(
                pl.coalesce(f"{axis}_last", axis).alias(axis) for axis in "xyz"
            ).drop("x_last", "y_last", "z_last")
        con.execute(text("""
            CREATE TABLE star (nth INT, id_star BIGINT, name VARCHAR, qty_own INT, qty_ties INT, year INT, genre VARCHAR, qty_has BIGINT, x FLOAT, y FLOAT, z FLOAT)
        """))
        # DuckDB reads the frame itself: to write so many rows one by one takes half a minute
        con.execute(text("register(:name, :frame)"), {"name": "star_frame", "frame": stars.to_arrow()})
        # In the order in which the picture has them, yours first
        con.execute(text("""
            INSERT INTO star SELECT ROW_NUMBER() OVER (ORDER BY qty_own DESC, qty_ties DESC, id_star) - 1 AS nth, * FROM star_frame ORDER BY nth
        """))
        con.execute(text("DROP VIEW star_frame"))
        con.execute(text("ALTER TABLE star_album DROP COLUMN name_star"))


def _placed(lit: pl.DataFrame, dark: pl.DataFrame, ties: pl.DataFrame, lines: dict) -> pl.DataFrame:
    """All stars, the lit ones first, each with its place."""
    genres = sorted(genre for genre in lit["genre"].unique() if genre)
    column = {genre: i for i, genre in enumerate(genres)}
    shining = Lit(
        ids=lit["id_star"].to_numpy(),
        years=lit["year"].fill_null(YEAR_UNKNOWN).to_numpy(),
        genres=np.array([column.get(genre, -1) for genre in lit["genre"]], int),
        galaxies=lit["id_galaxy"].fill_null(ALONE).to_numpy(),
    )
    near = places_of_lit(shining, lines)
    far, qty_ties, main = places_of_dark(
        ids=dark["id_star"].to_numpy(), years=dark["year"].fill_null(YEAR_UNKNOWN).to_numpy(), lit=shining, near=near, qty_genres=len(genres),
        ties=Ties(
            dark=np.searchsorted(dark["id_star"].to_numpy(), ties["id_star"].to_numpy()),
            lit=np.searchsorted(shining.ids, ties["id_lit"].to_numpy()),
            qty=ties["qty"].to_numpy(),
        ),
    )
    columns = ["id_star", "name", "qty_own", "qty_ties", "year", "genre", "qty_has"]
    lit = lit.with_columns(pl.lit(0).alias("qty_ties")).select(columns)
    dark = dark.with_columns(
        pl.lit(0).alias("qty_own"), pl.Series("qty_ties", qty_ties, pl.Int64),
        pl.Series("genre", [genres[one] if one >= 0 else None for one in main], pl.String),
    ).select(columns)
    place = pl.DataFrame(np.concatenate([near, far]), schema=["x", "y", "z"], orient="row")
    return pl.concat([pl.concat([lit, dark], how="vertical_relaxed"), place], how="horizontal")
