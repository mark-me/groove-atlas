"""Tests for what a load keeps to follow the value: the currency of a price, and the copies."""

import pytest
from test_loading import Stopped, stop_at


@pytest.mark.parametrize(
    ("setting", "currency"), [(None, None), ("", None), (" ", None), ("EUR", "EUR"), (" gbp ", "GBP")]
)
def test_the_setting_is_read(app_dir, setting, currency):
    from app_explorer.currency import chosen_currency

    assert chosen_currency(setting) == currency


@pytest.mark.parametrize("setting", ["euro", "NOK", "EUR&x=1"])
def test_a_currency_that_discogs_does_not_have_is_refused(app_dir, setting):
    from app_explorer.currency import chosen_currency

    with pytest.raises(ValueError, match="EUR"):
        chosen_currency(setting)


# The fake account has euros
@pytest.mark.parametrize(("setting", "stored"), [("", "EUR"), ("gbp", "GBP"), ("NOK", "EUR")])
def test_a_price_is_kept_with_its_currency(load, query, monkeypatch, setting, stored):
    monkeypatch.setenv("GROOVE_ATLAS_CURRENCY", setting)

    load(11, 12)

    # Record 11 is not for sale
    assert query("SELECT id_release, amt_price_lowest, currency FROM release_stats ORDER BY 1") == [
        (11, None, None), (12, 12.5, stored),
    ]


def test_after_a_change_the_prices_from_before_stay(load, query, monkeypatch):
    load(12)
    monkeypatch.setenv("GROOVE_ATLAS_CURRENCY", "GBP")
    load(12)

    assert query("SELECT currency FROM release_stats ORDER BY dt_loaded") == [("EUR",), ("GBP",)]


def test_a_database_from_before_keeps_its_prices(load, query, app_dir):
    from db_operations import DBStorage, close_database

    load(12)
    path = str(app_dir / "collection.db")
    db = DBStorage(path)
    db.execute_sql("ALTER TABLE release_stats DROP COLUMN currency")
    db.execute_sql("DROP TABLE collection_copies")
    # Or the file that the load copies does not have it yet
    close_database(path)

    load(12)

    assert query("SELECT amt_price_lowest, currency FROM release_stats ORDER BY dt_loaded") == [(12.5, None), (12.5, "EUR")]
    assert query("SELECT id_release FROM collection_copies") == [(12,)]


def test_each_load_keeps_the_copies_of_that_moment(load, query):
    load(11, 12)
    load(12, 13)

    copies = """
        SELECT v.nr, list(c.id_release ORDER BY c.id_release), list(DISTINCT c.date_added)
        FROM (SELECT dt_loaded, row_number() OVER (ORDER BY dt_loaded) AS nr FROM collection_value) v
        INNER JOIN collection_copies c ON c.dt_loaded = v.dt_loaded GROUP BY v.nr ORDER BY v.nr
    """
    added = ["2020-01-01T00:00:00-08:00"]
    assert query(copies) == [(1, [11, 12], added), (2, [12, 13], added)]
    assert query("SELECT count(*), count(DISTINCT id_instance) FROM collection_copies") == [(4, 3)]


# Before the copies are kept, and after it: in the lists that are refreshed. A record that was sold
# or bought meanwhile counts as it is when the load goes on
@pytest.mark.parametrize("address", ["/marketplace/stats/12", "/artists/1/releases"])
def test_a_load_that_goes_on_keeps_them_once(load, query, address):
    load(11, 12)

    with pytest.raises(Stopped):
        load(11, 12, before=stop_at(address))
    load(12, 14)

    assert query("SELECT count(*) FROM collection_value") == [(2,)]
    assert query("""
        SELECT id_release FROM collection_copies
        WHERE dt_loaded = (SELECT MAX(dt_loaded) FROM collection_value) ORDER BY 1
    """) == [(12,), (14,)]
    assert query("SELECT count(*) FROM collection_copies") == [(4,)]


@pytest.mark.parametrize(("setting", "warns"), [(None, False), ("EUR", False), ("NOK", True)])
def test_the_settings_page_names_a_currency_that_does_not_exist(web, client, monkeypatch, setting, warns):
    monkeypatch.setattr(web.discogs, "check_user_tokens", lambda: True)
    monkeypatch.setitem(web.config, "currency", setting)

    assert ("GROOVE_ATLAS_CURRENCY" in client.get("/config").text) == warns
