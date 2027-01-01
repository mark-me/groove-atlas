"""The tables a load fills.

They are made before the load, so that a table is there when a collection has nothing for it,
and its columns do not depend on which record happens to come first.
"""

from db_operations import DBStorage

TABLES = {
    "collection_value": "dt_loaded TIMESTAMP, qty_collection_items BIGINT, amt_maximum VARCHAR, "
    "amt_median VARCHAR, amt_minimum VARCHAR",
    "collection_items": "id_release BIGINT, date_added VARCHAR, id_instance BIGINT, title VARCHAR, "
    "id_master BIGINT, api_master VARCHAR, api_release VARCHAR, url_thumbnail VARCHAR, "
    "url_cover VARCHAR, year_released BIGINT, rating BIGINT, dt_loaded TIMESTAMP",
    # Which copies there were at each load. Its `dt_loaded` is that of the load in `collection_value`
    "collection_copies": "dt_loaded TIMESTAMP, id_instance BIGINT, id_release BIGINT, date_added VARCHAR",
    "release": "id_release BIGINT, id_master BIGINT, title VARCHAR, url_thumbnail VARCHAR, "
    "url_cover VARCHAR, year BIGINT, url_release VARCHAR, country VARCHAR",
    "release_artists": "id_artist BIGINT, id_release BIGINT, dt_loaded TIMESTAMP",
    "release_labels": "id_release BIGINT, id_label BIGINT, name_label VARCHAR, catno VARCHAR, "
    "dt_loaded TIMESTAMP",
    # `terms`: the fixed terms of Discogs, such as "LP, Numbered", and `about` its free text, such as "Blue, 180g".
    # Each load stores it again
    "release_formats": "id_release BIGINT, name_format VARCHAR, qty_format VARCHAR, "
    "dt_loaded TIMESTAMP, terms VARCHAR, about VARCHAR",
    # Who did something for the record that is no artist: a studio, a pressing plant. `role` is what Discogs calls
    # it, such as "Recorded At". Each load stores it again
    "release_companies": "id_release BIGINT, id_company BIGINT, name_company VARCHAR, role VARCHAR, dt_loaded TIMESTAMP",
    "release_genres": "id_release BIGINT, name_genre VARCHAR, dt_loaded TIMESTAMP",
    "release_styles": "id_release BIGINT, name_style VARCHAR, dt_loaded TIMESTAMP",
    "release_credits": "id_release BIGINT, name_artist VARCHAR, role VARCHAR, id_artist BIGINT, "
    "api_artist VARCHAR, dt_loaded TIMESTAMP",
    "release_tracks": "id_release BIGINT, position VARCHAR, title VARCHAR, duration VARCHAR, "
    "dt_loaded TIMESTAMP",
    "release_track_artists": "id_release BIGINT, name_artist VARCHAR, role VARCHAR, "
    "id_artist BIGINT, api_artist VARCHAR, position VARCHAR, dt_loaded TIMESTAMP",
    "release_videos": "id_release BIGINT, url_video VARCHAR, title VARCHAR, duration BIGINT, "
    "dt_loaded TIMESTAMP",
    # `currency`: empty from before it was kept, when it was that of the account at Discogs
    "release_stats": "id_release BIGINT, dt_loaded TIMESTAMP, qty_for_sale BIGINT, "
    "amt_price_lowest DOUBLE, qty_has BIGINT, qty_want BIGINT, avg_rating DOUBLE, "
    "qty_ratings BIGINT, currency VARCHAR",
    # `dt_releases_asked`: when Discogs last answered for `artist_masters`, also if it had nothing
    "artist": "id_artist BIGINT, name_artist VARCHAR, profile VARCHAR, dt_releases_asked TIMESTAMP",
    "artist_masters": "id_artist BIGINT, id_master BIGINT, title VARCHAR, type VARCHAR, "
    "id_main_release BIGINT, name_artist VARCHAR, role VARCHAR, year BIGINT, url_thumb VARCHAR, "
    "dt_loaded TIMESTAMP, name_format VARCHAR, qty_has BIGINT, qty_want BIGINT",
    "artist_images": "id_artist BIGINT, type VARCHAR, url_image VARCHAR, url_image_150 VARCHAR, "
    "width_image BIGINT, height_image BIGINT, dt_loaded TIMESTAMP",
    # Who is on the records and was asked for a picture, also if Discogs had none
    "picture_asked": "id_artist BIGINT, dt_asked TIMESTAMP",
    # The wantlist of the account, as it was at the last load that could read it
    # `name_artist`: all who it is by, in one text, as an album by others is in no other table
    "wantlist": "id_release BIGINT, id_master BIGINT, title VARCHAR, dt_loaded TIMESTAMP, "
    "name_artist VARCHAR, year BIGINT, url_thumb VARCHAR",
    # What is missing of an artist and was asked for: `type` and `id_album` are those of `artist_masters`.
    # `is_known`: whether Discogs has it. `url_cover` is larger than the picture in `artist_masters`
    "album": "type VARCHAR, id_album BIGINT, is_known BOOLEAN, dt_asked TIMESTAMP, url_cover VARCHAR",
    "album_genres": "type VARCHAR, id_album BIGINT, name_genre VARCHAR",
    "album_styles": "type VARCHAR, id_album BIGINT, name_style VARCHAR",
    "album_tracks": "type VARCHAR, id_album BIGINT, position VARCHAR, title VARCHAR, duration VARCHAR",
    "album_track_artists": "type VARCHAR, id_album BIGINT, name_artist VARCHAR, role VARCHAR, "
    "id_artist BIGINT, position VARCHAR",
    "album_videos": "type VARCHAR, id_album BIGINT, url_video VARCHAR, title VARCHAR, duration BIGINT",
    "artist_aliases": "id_artist BIGINT, id_alias BIGINT, name_alias VARCHAR, api_alias VARCHAR, "
    "url_thumbnail VARCHAR, dt_loaded TIMESTAMP",
    "artist_groups": "id_artist BIGINT, id_group BIGINT, name_group VARCHAR, api_group VARCHAR, "
    "is_active BOOLEAN, url_thumbnail VARCHAR, dt_loaded TIMESTAMP",
    "artist_members": "id_artist BIGINT, id_member BIGINT, name_member VARCHAR, "
    "api_member VARCHAR, is_active BOOLEAN, url_thumbnail VARCHAR, dt_loaded TIMESTAMP",
    "artist_urls": "id_artist BIGINT, url VARCHAR, dt_loaded TIMESTAMP",
    # Where an artist comes from, by Wikidata, for who was asked for, also if it does not know. `how`: `born` or
    # `formed`. Without a place there can be a `country`, by its code of two letters
    "artist_place": "id_artist BIGINT, dt_asked TIMESTAMP, how VARCHAR, id_place VARCHAR, name_place VARCHAR, "
    "country VARCHAR, longitude DOUBLE, latitude DOUBLE",
    # What kind of album a master of Discogs is, by Wikidata: `studio`, `live`, `compilation` and so on. For the
    # artists who were asked for, with one row without a master when it knows none of their albums
    "album_kind": "id_artist BIGINT, dt_asked TIMESTAMP, id_master BIGINT, kind VARCHAR",
    # The studio albums of the labels that are turned on, by Wikidata: a row for each artist of each. `id_artist` is
    # that of Discogs. With one row without a master for a label of which it knows no album
    "label_album": "id_label BIGINT, dt_asked TIMESTAMP, id_master BIGINT, title VARCHAR, year BIGINT, "
    "qty_articles BIGINT, id_artist BIGINT, name_artist VARCHAR",
    # The version of the app that began the last load, in one row
    "load_version": "version VARCHAR",
}

# What earlier versions made and no page reads
UNUSED = (
    "artist_relations", "role", "group_membership", "artist_vertices", "thumbnails", "artist_community",
)


def create_tables(db: DBStorage) -> None:
    """Makes the tables, and the columns, that are not there yet, and drops those of `UNUSED`.

    Args:
        db (DBStorage): The database to make them in.
    """
    for name_table, columns in TABLES.items():
        db.execute_sql(f"CREATE TABLE IF NOT EXISTS {name_table} ({columns})")
        # A table from before a column was added here
        there = db.columns(name_table)
        for column in columns.split(", "):
            name_column, type_data = column.split()
            if name_column not in there:
                db.column_add(name_table=name_table, name_column=name_column, type_data=type_data)
    for name_table in UNUSED:
        db.drop_table(name_table)
