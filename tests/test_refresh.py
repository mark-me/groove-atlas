"""Tests for the lists of releases that a load fetches again."""

import datetime as dt
import re

import fake_discogs
import pytest
from discogs_client.exceptions import HTTPError, MalformedResponseError
from requests.exceptions import ConnectionError as RequestsConnectionError
from test_loading import Stopped, everything, stop_at

from db_operations import DBStorage, close_database


@pytest.fixture
def execute(app_dir):
    """Changes the database that the next load copies."""

    def run(sql: str) -> None:
        DBStorage(str(app_dir / "collection.db")).execute_sql(sql)
        # What is still in the .wal does not come along with the copy
        close_database(str(app_dir / "collection.db"))

    return run


@pytest.fixture
def new_release(monkeypatch):
    """Solo, artist 5, brings out another album."""
    album = fake_discogs._by_solo(300, "Brand new", has=1)
    return lambda: monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", [*fake_discogs.DISCOGRAPHY, album])


@pytest.fixture
def limit(monkeypatch):
    return lambda number: monkeypatch.setattr(
        "app_explorer.discogs_extractor.extractor_collection.LISTS_PER_LOAD", number
    )


@pytest.fixture
def asked_in_order(execute):
    """Puts artists in this order, the one that was asked for longest ago first."""

    def run(*artists: int) -> None:
        for days, id_artist in enumerate(artists):
            execute(
                f"UPDATE artist SET dt_releases_asked = TIMESTAMP '2020-01-01' + INTERVAL {days} DAY "
                f"WHERE id_artist = {id_artist}"
            )

    return run


@pytest.fixture
def refreshed(load):
    """Loads, and gives the artists whose releases were asked for."""

    def run(*collection: int) -> list:
        asked = []
        load(*collection, before=asked.append)
        found = [re.search(r"/artists/(\d+)/releases", url) for url in asked]
        return list(dict.fromkeys(int(match[1]) for match in found if match))

    return run


def ids(query, id_artist: int = 5) -> list:
    return [id_ for (id_,) in query(f"SELECT id_master FROM artist_masters WHERE id_artist = {id_artist}")]


def test_a_new_release_shows_up_after_a_later_load(load, client, query, new_release):
    load(14)
    before = ids(query)
    assert "Brand new" not in client.get("/artist/5").text
    new_release()

    load(14)

    assert "Brand new" in client.get("/artist/5").text
    assert sorted(ids(query)) == sorted([*before, 300])


def test_what_is_new_in_this_load_is_not_fetched_twice(load, refreshed):
    asked = []
    load(11, 14, before=asked.append)
    assert len([url for url in asked if "/artists/" in url]) == len({url for url in asked if "/artists/" in url})

    # Artist 2 is new now, and the others are not
    steps = [state["meta"] for state in load(11, 12, 14)]
    assert {state["artists"] for state in steps if state["step"] == "releases"} == {0, 2}


def test_the_oldest_lists_go_first_up_to_a_number(load, asked_in_order, refreshed, limit):
    load(11, 12, 13, 14)
    asked_in_order(3, 5, 1, 4, 2)
    limit(2)

    assert refreshed(11, 12, 13, 14) == [3, 5]
    # Artist 4 has no releases, and gets its turn like the others
    assert refreshed(11, 12, 13, 14) == [1, 4]
    assert refreshed(11, 12, 13, 14) == [2, 3]


def test_an_artist_who_left_the_collection_is_not_refreshed(load, refreshed):
    load(11, 14)

    assert refreshed(11) == [1]


def test_a_database_from_before_goes_by_the_date_of_the_releases(load, execute, refreshed, limit):
    load(11, 12, 13, 14)
    execute("ALTER TABLE artist DROP COLUMN dt_releases_asked")
    execute("UPDATE artist_masters SET dt_loaded = TIMESTAMP '2020-01-01' WHERE id_artist = 5")
    limit(2)

    # Of artist 4 nothing says when it was asked for
    assert refreshed(11, 12, 13, 14) == [4, 5]


@pytest.mark.parametrize("address", ["/artists/5", "/artists/1/releases?page=2", "/artists/1/releases?page=1"])
def test_a_load_that_stops_while_it_refreshes_goes_on(load, query, app_dir, new_release, limit, asked_in_order, address):
    limit(3)
    load(11, 12, 13, 14)
    asked_in_order(1, 5, 3, 2, 4)
    new_release()
    before = (app_dir / "collection.db").read_bytes()
    load(11, 12, 13, 14)
    whole = everything(query)
    assert 300 in ids(query)
    close_database(str(app_dir / "collection.db"))
    (app_dir / "collection.db").write_bytes(before)

    with pytest.raises(Stopped):
        load(11, 12, 13, 14, before=stop_at(address))
    load(11, 12, 13, 14)

    assert everything(query) == whole


def test_a_load_that_goes_on_does_not_refresh_more_or_again(load, refreshed, limit, asked_in_order):
    load(11, 12, 13, 14)
    asked_in_order(1, 2, 3, 4, 5)
    limit(3)
    with pytest.raises(Stopped):
        load(11, 12, 13, 14, before=stop_at("/artists/3/releases"))

    assert refreshed(11, 12, 13, 14) == [3]


def test_a_list_is_replaced_as_a_whole_or_not_at_all(load, query, app_dir, monkeypatch):
    import polars as pl

    load(14)
    before = ids(query)
    db = DBStorage(str(app_dir / "collection.db"))
    write = pl.DataFrame.write_database

    def write_and_stop(self, **kwargs):
        write(self, **kwargs)
        raise Stopped

    with monkeypatch.context() as patch:
        patch.setattr(pl.DataFrame, "write_database", write_and_stop)
        with pytest.raises(Stopped):
            db.replace_rows(pl.DataFrame([{"id_artist": 5, "id_master": 1}]), "artist_masters", "id_artist", 5)

    assert ids(query) == before


@pytest.mark.parametrize(
    "error, again",
    [(MalformedResponseError(200, b"<html>"), True), (HTTPError("Server error", 500), True), (HTTPError("Not found", 404), False)],
)
@pytest.mark.parametrize("address", ["/artists/1/releases?page=2", "/artists/1"])
def test_what_discogs_cannot_give_keeps_the_old_list(load, query, refreshed, limit, asked_in_order, error, again, address):
    def fail(url):
        if address in url:
            raise error

    load(11, 14)
    asked_in_order(1, 5)
    before = ids(query, 1)
    limit(1)
    load(11, 14, before=fail)
    assert ids(query, 1) == before

    # A failure is tried first in the next load, a "no" waits for its turn
    assert refreshed(11, 14) == ([1] if again else [5])


def test_no_connection_while_refreshing_does_not_hold_up_the_new_records(load, query, monkeypatch):
    says = []

    def fail(url):
        if "/artists/1" in url:
            # As after the last try: it said that it waits, and not that Discogs answers again
            says[-1](True)
            raise RequestsConnectionError

    monkeypatch.setattr(
        "app_explorer.discogs_extractor.discogs.be_patient", lambda client, on_wait: says.append(on_wait)
    )
    load(11)
    before = ids(query, 1)

    told = [state["meta"] for state in load(11, 14, before=fail)]

    assert query("SELECT id_release FROM collection_items ORDER BY 1") == [(11,), (14,)]
    assert ids(query, 1) == before
    # The page no longer says that the load waits for Discogs
    assert any(state["waiting"] for state in told if state["step"] == "releases")
    assert not any(state["waiting"] for state in told if state["step"] == "connections")


def test_the_page_shows_how_far_the_refresh_is(load):
    load(11, 12, 14)

    told = [state["meta"] for state in load(11, 12, 14)]

    assert list(dict.fromkeys(state["step"] for state in told)) == ["start", "value", "records", "releases", "connections"]
    refreshing = [(state["artist"], state["artists"]) for state in told if state["step"] == "releases"]
    assert list(dict.fromkeys(refreshing)) == [(0, 0), (1, 3), (2, 3), (3, 3)]


def test_the_page_of_an_artist_says_from_when_its_list_is(load, client, execute):
    load(13, 14)
    execute("UPDATE artist_masters SET dt_loaded = TIMESTAMP '2020-03-05' WHERE id_artist = 5")

    assert "as Discogs had it on 5 March 2020" in client.get("/artist/5").text
    # Discogs has nothing by artist 4
    assert "as Discogs had it" not in client.get("/artist/4").text

    load(13, 14)
    today = dt.date.today()
    assert f"as Discogs had it on {today.day} {today:%B %Y}" in client.get("/artist/5").text
