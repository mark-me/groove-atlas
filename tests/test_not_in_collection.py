"""Tests for what an artist made that is not in the collection."""

import re


def missing(page: str) -> list:
    """The releases that are missed among everything the artist made."""
    part = page.partition('<section id="work"')[2].partition("</section>")[0]
    return re.findall(r'<a href="(?:https://www\.discogs\.com|/album)/(\w+/\d+)"', part)


def test_an_artist_shows_what_is_not_in_the_collection_the_best_known_first(load, app_dir, client):
    from app_explorer.analytics import Artists

    load(14)

    found = Artists(str(app_dir / "collection.db")).not_in_collection(5)["missing"]

    assert [(row["type"], row["id_master"], row["title"]) for row in found] == [
        ("master", 202, "Well known"),
        ("master", 201, "Little known"),
        ("release", 203, "One version"),
    ]
    # On the page they are in the order of time
    assert sorted(missing(client.get("/artist/5").text)) == ["master/201", "master/202", "release/203"]


def test_a_compilation_loads_without_the_releases_of_various(load, client, query):
    load(14, 17)

    assert query("SELECT COUNT(*) FROM artist_masters WHERE id_artist = 194") == [(0,)]
    assert client.get("/artist/194").status_code == 404


def test_a_database_from_before_the_numbers_shows_the_list_and_gets_them_with_a_load(load, client, query, app_dir):
    from db_operations import DBStorage

    load(14)
    for column in ("qty_has", "qty_want", "name_format"):
        DBStorage(str(app_dir / "collection.db")).execute_sql(f"ALTER TABLE artist_masters DROP COLUMN {column}")
    assert len(missing(client.get("/artist/5").text)) == 3

    from app_explorer.discogs_extractor.schema import create_tables

    create_tables(DBStorage(str(app_dir / "collection.db")))

    assert query("SELECT COUNT(qty_has) FROM artist_masters") == [(0,)]
