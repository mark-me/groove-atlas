"""Which releases count as in the collection, and what is missing of its artists."""

from app_explorer.hidden import hidden_keys
from app_explorer.names import NOBODY, plain_name
from db_operations import DBStorage

# Of each artist, a load gets the details of so many of the best known that are missing
ALBUMS_PER_ARTIST = 10
# Of whom the collection has so many albums, it is worth to know which of their albums are studio albums
ALBUMS_SOME = 3

# Which releases of the collection are the same album: the master, or minus the release without one
SQL_ALBUM = """(
    SELECT ci.id_release,
        COALESCE(NULLIF(MAX(ci.id_master), 0), NULLIF(MAX(r.id_master), 0), -ci.id_release) AS id_album
    FROM collection_items ci
    LEFT JOIN release r ON r.id_release = ci.id_release
    GROUP BY ci.id_release
)"""

# The same with the type and the id of the album, as the lists of Discogs have them
SQL_STAR_ALBUM = f"""(
    SELECT id_release, IF(id_album > 0, 'master', 'release') AS type, ABS(id_album) AS id_album FROM {SQL_ALBUM}
)"""

# As `SQL_ALBUM`, with the pressing of the album that was added first (`id_first`): the one that the pages show
SQL_PRESSINGS = f"""(
    SELECT one.id_release, one.id_album,
        FIRST_VALUE(one.id_release) OVER (
            PARTITION BY one.id_album ORDER BY MIN(ci.date_added) NULLS LAST, one.id_release
        ) AS id_first
    FROM {SQL_ALBUM} one INNER JOIN collection_items ci ON ci.id_release = one.id_release
    GROUP BY one.id_release, one.id_album
)"""

# The artists with a record of their own in the collection
SQL_YOURS = f"""
    SELECT DISTINCT a.id_artist, a.name_artist FROM artist a
    INNER JOIN release_artists ra ON ra.id_artist = a.id_artist
    INNER JOIN collection_items ci ON ci.id_release = ra.id_release
    WHERE a.id_artist NOT IN {NOBODY}
"""

# What is in the collection, for after WITH. A master stands for all versions of an album: having one
# version is having the album. What it leads to is the pressing that was added first.
SQL_OWNED = f"""
    owned AS (
        SELECT 'release' AS type, id_release AS id, id_release FROM collection_items
        UNION ALL
        SELECT 'master', id_master, id_release FROM collection_items
        UNION ALL
        SELECT 'master', r.id_master, r.id_release FROM release r
        INNER JOIN collection_items ci ON ci.id_release = r.id_release
    ),
    owned_once AS (
        SELECT owned.type, owned.id, MIN(pressing.id_first) AS id_release_owned
        FROM owned INNER JOIN {SQL_PRESSINGS} pressing ON pressing.id_release = owned.id_release
        GROUP BY owned.type, owned.id
    )
"""


def missing_of_label(db: DBStorage, id_label: int, qty: int) -> dict | None:
    """What a label released that is missing, by what Wikidata knows, the best known first.

    Args:
        db (DBStorage): The database to look in.
        id_label (int): The id of the label at Discogs.
        qty (int): How many at most, half of them by artists who are not in the collection when there
            are that many.

    Returns:
        dict | None: Whether Wikidata has any album of it (`is_known`), the albums by artists who have no
            record of their own in the collection (`new`), and those by artists who have (`have`). Each has
            a `type`, `id`, `title`, `year`, `url_cover`, and the `artists`, each with a `name`, an
            `id_artist` and whether they have a page (`has_page`). None when a load has not asked for it.
    """
    if not db.table_exists("label_album"):
        return None
    sql = f"""
        WITH {SQL_OWNED},
        listed AS (SELECT id_master, MAX(NULLIF(url_thumb, '')) AS url_thumb FROM artist_masters WHERE type = 'master' GROUP BY id_master)
        SELECT la.id_master AS id, la.title, la.year, la.id_artist, COALESCE(yours.name_artist, la.name_artist) AS name_artist,
            yours.id_artist IS NOT NULL AS has_page, o.id IS NOT NULL AS is_owned,
            COALESCE(NULLIF(album.url_cover, ''), listed.url_thumb) AS url_cover
        FROM label_album la
        LEFT JOIN owned_once o ON o.type = 'master' AND o.id = la.id_master
        LEFT JOIN album ON album.type = 'master' AND album.id_album = la.id_master
        LEFT JOIN listed ON listed.id_master = la.id_master
        LEFT JOIN ({SQL_YOURS}) yours ON yours.id_artist = la.id_artist
        WHERE la.id_label = :id
        ORDER BY la.qty_articles DESC, la.year NULLS LAST, la.title, la.id_master, name_artist
    """
    rows = db.read_sql(sql, id=id_label).to_dicts()
    if not rows:
        return None
    hidden, albums = hidden_keys(db.file_db), {}
    for row in rows:
        if row["id"] is None or row["is_owned"] or ("master", row["id"]) in hidden:
            continue
        about = {"type": "master", "artists": []} | {name: row[name] for name in ("id", "title", "year", "url_cover")}
        artists = albums.setdefault(row["id"], about)["artists"]
        if row["name_artist"]:
            artists.append({"id_artist": row["id_artist"], "name": plain_name(row["name_artist"]), "has_page": row["has_page"]})
    new, have = [], []
    for album in albums.values():
        (have if any(by["has_page"] for by in album["artists"]) else new).append(album)
    new = new[: max(qty // 2, qty - len(have))]
    return {"is_known": rows[0]["id"] is not None, "new": new, "have": have[: qty - len(new)]}


def qty_albums_by_artist(db: DBStorage) -> dict:
    """On how many albums of the collection each artist is, by id."""
    sql = f"""
        SELECT ra.id_artist, COUNT(DISTINCT album.id_album) FROM release_artists ra
        INNER JOIN {SQL_ALBUM} album ON album.id_release = ra.id_release GROUP BY ra.id_artist
    """
    return dict(db.read_sql(sql).iter_rows())


def sql_with_albums() -> str:
    """A part of a query, with `with_albums`: the artists of whom the collection has some albums, `ALBUMS_SOME` at least."""
    return f"""
        with_albums AS (
            SELECT ra.id_artist FROM release_artists ra
            INNER JOIN {SQL_ALBUM} album ON album.id_release = ra.id_release
            WHERE ra.id_artist NOT IN {NOBODY}
            GROUP BY ra.id_artist HAVING COUNT(DISTINCT album.id_album) >= {ALBUMS_SOME}
        )
    """


def sql_missing(db: DBStorage, with_hidden: bool = False) -> str:
    """The start of a query, with `missing`: a row per release and artist in the collection.

    Args:
        db (DBStorage): The database that the query is for.
        with_hidden (bool): Whether what the owner has hidden is in it too.
    """
    hidden = set() if with_hidden else hidden_keys(db.file_db)
    listed = ", ".join(f"('{type_album}', {id_album})" for type_album, id_album in sorted(hidden))
    not_hidden = f"AND (am.type, am.id_master) NOT IN ({listed})" if listed else ""
    # A database from before the app kept them does not have these columns
    name_format, qty_has = (
        f"MAX(am.{column})" if db.column_exists("artist_masters", column) else "NULL"
        for column in ("name_format", "qty_has")
    )
    return f"""
        WITH {SQL_OWNED},
        missing AS (
            SELECT am.type, am.id_master AS id, am.id_artist, a.name_artist,
                MAX(am.title) AS title, MAX(NULLIF(am.year, 0)) AS year,
                MAX(am.url_thumb) AS url_thumb,
                {name_format} AS name_format, COALESCE({qty_has}, 0) AS qty_has
            FROM artist_masters am
            INNER JOIN artist a ON a.id_artist = am.id_artist
            WHERE am.role = 'Main'
                AND am.id_artist NOT IN {NOBODY}
                AND am.id_artist IN (
                    SELECT ra.id_artist FROM release_artists ra
                    INNER JOIN collection_items ci ON ci.id_release = ra.id_release
                )
                AND NOT EXISTS (
                    SELECT 1 FROM owned_once o WHERE o.type = am.type AND o.id = am.id_master
                )
                {not_hidden}
            GROUP BY am.type, am.id_master, am.id_artist, a.name_artist
        )
    """


def sql_to_fetch(db: DBStorage) -> str:
    """The start of a query, with `to_fetch`: the albums of which a next load gets the details.

    Those are the best known of each artist that were not asked for yet.

    Args:
        db (DBStorage): The database that the query is for.
    """
    return f"""
        {sql_missing(db)},
        ranked AS (
            SELECT *, ROW_NUMBER() OVER (PARTITION BY id_artist ORDER BY qty_has DESC, type, id) AS place
            FROM missing
        ),
        to_fetch AS (
            SELECT type, id, MAX(title) AS title, MAX(qty_has) AS qty_has FROM ranked r
            WHERE place <= {ALBUMS_PER_ARTIST}
                AND NOT EXISTS (SELECT 1 FROM album a WHERE a.type = r.type AND a.id_album = r.id)
            GROUP BY type, id
        )
    """


def sql_wanted(db: DBStorage) -> str:
    """A part of a query, with `wanted`: the type and the id of each album on the wantlist.

    Args:
        db (DBStorage): The database that the query is for.
    """
    # A database from before the app read the wantlist does not have the table
    if not db.table_exists("wantlist"):
        return "wanted AS (SELECT 'master' AS type, 0 AS id WHERE false)"
    # With one version on it, the album is on it
    return """
        wanted AS (
            SELECT 'release' AS type, id_release AS id FROM wantlist
            UNION
            SELECT 'master', id_master FROM wantlist WHERE id_master > 0
        )
    """


def add_wanted(rows: list, db: DBStorage, name_id: str = "id") -> None:
    """Adds to each release whether it is on the wantlist, as `is_wanted`.

    Args:
        rows (list): The releases, each with a `type` and an id.
        db (DBStorage): The database to look in.
        name_id (str): What the id is called.
    """
    wanted = set(db.read_sql(f"WITH {sql_wanted(db)} SELECT type, id FROM wanted").iter_rows())
    for row in rows:
        row["is_wanted"] = (row["type"], row[name_id]) in wanted


def with_details(db: DBStorage) -> set:
    """The albums that a load has the details of, so they have a page.

    Args:
        db (DBStorage): The database to look in.

    Returns:
        set: The type and the id of each.
    """
    # A database from before the app kept them does not have the table
    if not db.table_exists("album"):
        return set()
    return set(db.read_sql("SELECT type, id_album FROM album WHERE is_known").iter_rows())


def add_addresses(rows: list, details: set, name_id: str = "id") -> None:
    """Adds where a release opens: `album`, for the address of its page, and `url_discogs`.

    Args:
        rows (list): The releases, each with a `type` and an id.
        details (set): Which have a page, as `with_details` gives them. The others get None as `album`.
        name_id (str): What the id is called.
    """
    for row in rows:
        type_album, id_album = row["type"], row[name_id]
        row["url_discogs"] = f"https://www.discogs.com/{type_album}/{id_album}"
        has_page = (type_album, id_album) in details
        row["album"] = {"type_album": type_album, "id_album": id_album} if has_page else None
