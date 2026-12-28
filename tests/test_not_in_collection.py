"""Tests for what an artist made that is not in the collection."""

import re


def missing(page: str) -> list:
    """The releases in the part, which ends where the next one begins."""
    part = page.partition('id="collapseMissing"')[2].partition('class="accordion-item"')[0]
    return re.findall(r'<a href="https://www\.discogs\.com/(\w+/\d+)"[^>]*>([^<]+)</a>', part)


def test_an_artist_shows_what_is_not_in_the_collection_the_best_known_first(load, client):
    load(14)

    page = client.get("/artist/5").text

    assert missing(page) == [
        ("master/202", "Well known"),
        ("master/201", "Little known"),
        ("release/203", "One version"),
    ]
    assert "You have 2 of the 5 releases" in page
    assert "5,000 people have it" in page


def test_a_compilation_loads_without_the_releases_of_various(load, client, query):
    load(14, 17)

    assert query("SELECT COUNT(*) FROM artist_masters WHERE id_artist = 194") == [(0,)]
    page = client.get("/artist/194")
    assert page.status_code == 200
    assert "Not in your collection" not in page.text


def test_a_database_from_before_the_numbers_shows_the_list_and_gets_them_with_a_load(load, client, query, app_dir):
    from db_operations import DBStorage

    load(14)
    for column in ("qty_has", "qty_want", "name_format"):
        DBStorage(str(app_dir / "collection.db")).execute_sql(f"ALTER TABLE artist_masters DROP COLUMN {column}")
    assert len(missing(client.get("/artist/5").text)) == 3

    from app_explorer.discogs_extractor.schema import create_tables

    create_tables(DBStorage(str(app_dir / "collection.db")))

    assert query("SELECT COUNT(qty_has) FROM artist_masters") == [(0,)]
