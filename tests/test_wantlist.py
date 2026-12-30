"""Tests for the wantlist: reading it in a load, and what the pages say of it. Artist 5 misses the
masters 201 and 202, and release 203.
"""

import re

import fake_discogs
import pytest
from discogs_client.exceptions import HTTPError
from test_loading import Stopped, stop_at

from db_operations import DBStorage


@pytest.fixture
def wants(monkeypatch):
    """Puts versions on the wantlist: (release, master), with 0 for one without a master."""
    return lambda *rows: monkeypatch.setattr(fake_discogs, "WANTS", [fake_discogs._want(*row) for row in rows])


def wanted(page: str) -> list:
    """The titles in the list of Discover that have the mark."""
    listed = page.rpartition("</section>")[2].partition("<details")[0]
    return [re.search(r'class="stretched-link">([^<]+)<', card)[1] for card in listed.split('<div class="card h-100')[1:] if "On your wantlist" in card]


def titles(client, query: str = "") -> list:
    return re.findall(r'class="stretched-link">([^<]+)<', client.get(f"/discover?{query}").text)


# The load


def test_each_load_reads_the_wantlist_as_it_is(load, wants, query):
    wants((2021, 202), (203, 0))
    load(14)
    kept = "SELECT id_release, id_master, title FROM wantlist ORDER BY 1"
    # More than one page
    assert query(kept) == [(203, None, "Wanted"), (2021, 202, "Wanted")]

    wants((2011, 201))
    load(14)
    assert query(kept) == [(2011, 201, "Wanted")]

    wants()
    load(14)
    assert query(kept) == []


@pytest.mark.parametrize("page", ["page=1&", "page=2&"])
def test_without_an_answer_the_one_of_before_stays_and_the_load_goes_on(load, wants, query, page):
    wants((203, 0))
    load(14)
    wants((2011, 201), (2021, 202))

    def fail(url):
        if "/wants" in url and page in f"{url}&":
            raise HTTPError("Too bad.", 500)

    load(12, 14, before=fail)

    assert query("SELECT id_release FROM wantlist") == [(203,)]
    assert query("SELECT COUNT(*) FROM collection_items") == [(2,)]


def test_a_load_that_goes_on_does_not_ask_again(load, wants):
    wants((203, 0))
    with pytest.raises(Stopped):
        load(14, before=stop_at("/masters/202"))
    asked = []

    load(14, before=asked.append)

    assert not [url for url in asked if "/wants" in url]


# The pages


def test_any_version_marks_the_album_everywhere(load, wants, client):
    # Another pressing of 202 than the one Discogs calls the main one, and one without a master
    wants((9999, 202), (203, 0))
    load(14)

    page = client.get("/discover").text

    assert wanted(page) == ["Well known", "One version"]
    radar = re.findall(r'class="radar-release([^"]*)"[^>]*aria-label="([^"]+)"', page)
    assert {label.partition(" by ")[0]: ("is-wanted" in kind, "on your wantlist" in label) for kind, label in radar} == {
        "Well known": (True, True), "Little known": (False, False), "One version": (True, True),
    }
    assert "A square is on your wantlist" in page
    work = client.get("/artist/5").text.partition('id="work"')[2]
    marked = [item for item in work.split("<li ")[1:] if "On your wantlist" in item]
    assert [re.search(r"</span>([^<]+)</a>", item)[1] for item in marked] == ["One version", "Well known"]
    assert "On your wantlist" in client.get("/album/master/202").text
    assert "On your wantlist" not in client.get("/album/master/201").text


def test_a_number_of_a_release_is_not_that_of_an_album(load, wants, client):
    # Release 202 has nothing to do with master 202
    wants((202, 0))
    load(14)

    assert wanted(client.get("/discover").text) == []


def test_the_choice_works_together_with_the_others(load, wants, client, app_dir):
    wants((9999, 202), (203, 0))
    load(14)
    DBStorage(str(app_dir / "collection.db")).execute_sql("UPDATE artist_masters SET year = 1985 WHERE id_master = 202")

    assert titles(client, "wantlist=only") == ["Well known", "One version"]
    assert titles(client, "wantlist=without") == ["Little known"]
    assert titles(client, "wantlist=only&decade=1980") == ["Well known"]
    assert titles(client, "wantlist=without&decade=1980") == []
    assert titles(client, "wantlist=only&genre=Jazz&all=1") == ["Well known"]
    assert titles(client, "wantlist=nonsense") == titles(client)
    page = client.get("/discover?wantlist=only").text
    assert re.findall(r'<option value="(\w*)" selected>(?:On|Not|With)', page) == ["only"]


def test_the_next_pages_keep_the_choice(load, wants, client, monkeypatch):
    from app_explorer.analytics import discover

    monkeypatch.setattr(discover, "QTY_PER_PAGE", 1)
    wants((9999, 202), (203, 0))
    load(14)

    assert "wantlist=only" in re.search(r'href="([^"]+)">Next<', client.get("/discover?wantlist=only").text)[1]


def test_what_is_on_it_by_others_is_counted(load, wants, client):
    # Two versions of an album by someone else, one that is missing, and a version of record 14
    wants((71, 700), (72, 700), (9999, 202), (9998, 114))
    load(14)

    assert "Your wantlist has 1 more, which is not among" in client.get("/discover").text
    assert "wanted-elsewhere" not in client.get("/discover?wantlist=without").text


@pytest.mark.parametrize("before", [False, True])
def test_without_a_wantlist_the_choice_is_not_there(load, client, app_dir, before):
    load(14)
    if before:  # A database from before the app read it
        DBStorage(str(app_dir / "collection.db")).execute_sql("DROP TABLE wantlist")

    page = client.get("/discover?wantlist=only").text

    assert 'name="wantlist"' not in page and "On your wantlist" not in page
    assert len(titles(client, "wantlist=only")) == 3
    assert client.get("/artist/5").status_code == client.get("/album/master/202").status_code == 200


def test_what_is_hidden_stays_hidden_and_is_not_counted_as_by_others(load, wants, client):
    wants((9999, 202))
    load(14)
    client.post("/album/master/202/hide", headers={"X-Groove-Atlas": "1"})

    assert titles(client, "wantlist=only") == []
    assert "wanted-elsewhere" not in client.get("/discover").text
