"""Tests for the pages with a database that an earlier version made."""

import pytest

from db_operations import DBStorage


@pytest.fixture
def of_v0_5(load, app_dir):
    """The collection as v0.5.0 left it: loaded, and without what v0.6.0 added."""
    load(11, 12, 14)
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DROP TABLE collection_copies")
    db.execute_sql("ALTER TABLE release_stats DROP COLUMN currency")
    return db


@pytest.mark.parametrize(
    "address", ["/", "/artists", "/artist/5", "/collection_items", "/collection_item/12", "/discover", "/connections", "/people", "/figures", "/figures/value", "/figures/rare"]
)
def test_each_page_opens_before_the_next_load(of_v0_5, client, address):
    assert client.get(address).status_code == 200


def test_figures_shows_what_was_loaded_before(of_v0_5, client):
    value = client.get("/figures/value").text

    assert 'id="value"' in value and 'id="wanted"' in client.get("/figures/rare").text
    # What needs the new table says that it waits for the next load
    assert "From the next load on, you see here what your records are offered for" in value
