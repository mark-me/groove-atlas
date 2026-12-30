"""Tests for the cards on the first page: something of today for each part of the app."""

import datetime as dt
import re

import pytest

from db_operations import DBStorage

DAY = dt.date(2026, 12, 29)


@pytest.fixture
def home(app_dir):
    from app_explorer.analytics import home

    return home


@pytest.fixture
def file_db(app_dir):
    return str(app_dir / "collection.db")


@pytest.fixture
def execute(file_db):
    return lambda sql: DBStorage(file_db).execute_sql(sql)


def cards(page: str) -> dict:
    """The addresses in each card, by its head: of the title and of the other link."""
    part = page.partition('<section id="today"')[2].partition("</section>")[0]
    return {
        re.search(r'class="today-head">([^<]+)<', card)[1]: re.findall(r'href="([^"]+)"', card)
        for card in part.split("<li>")[1:]
    }


def test_there_is_a_card_for_each_part_of_the_app(load, client, execute):
    load(11, 12, 13, 14)
    execute("INSERT INTO release_credits (id_artist, name_artist, role, id_release) SELECT 50, 'Max', 'Drums', UNNEST([11, 12, 14])")

    page = client.get("/").text
    found = cards(page)

    assert list(found) == ["Out of your collection", "Worth finding", "On many of your records", "When your music is from"]
    assert found["Out of your collection"][1] == "/collection_items"
    assert found["Worth finding"][0].startswith(("https://www.discogs.com/", "/album/")) and found["Worth finding"][1] == "/discover"
    assert found["On many of your records"][1] == "/connections"
    assert found["When your music is from"] == ["/figures?music=1990#chosen", "/figures"]
    assert "4 of your 4 records." in page
    for addresses in found.values():
        assert all(client.get(a.partition("#")[0]).status_code in (200, 302) for a in addresses if a.startswith("/"))


def test_the_record_of_today_is_that_of_records(load, web, client, monkeypatch):
    load(11, 12, 13, 14, 15, 16)

    seen = set()
    for days in range(8):
        monkeypatch.setattr(web, "today", lambda days=days: DAY + dt.timedelta(days))
        [first, _] = cards(client.get("/").text)["Out of your collection"]
        opener = client.get("/collection_items").text.partition('id="today"')[2].partition("</section>")[0]
        assert f'<a class="pill is-main" href="{first}">' in opener
        seen.add(first)
    assert len(seen) > 1


def test_worth_finding_is_missing_and_says_how_many_there_are_by_the_artist(load, home, file_db):
    load(12, 14)

    found = [home.cards(file_db, DAY + dt.timedelta(days))["missing"] for days in range(20)]

    # Artist 5 made these, and 2 has one that is not there either. Not 114, a version of record 14
    assert {release["id"] for release in found} <= {201, 202, 203} | {r["id"] for r in found if r["artist"]["id_artist"] == 2}
    assert 114 not in {release["id"] for release in found} and len({release["id"] for release in found}) > 1
    assert {release["qty_records"] for release in found} == {1}


def test_someone_on_many_records_has_the_right_numbers(load, home, file_db, execute):
    load(11, 12, 15, 17)
    # Records 11 and 15 are by the same artist, and "Various" of 17 is none
    execute("INSERT INTO release_credits (id_artist, name_artist, role, id_release) SELECT 50, 'Max', 'Drums', UNNEST([11, 12, 15, 17])")

    people = [home.cards(file_db, DAY + dt.timedelta(days))["person"] for days in range(20)]
    [max_] = [p for p in people if p["name_artist"] == "Max"][:1]

    assert (max_["qty_records"], max_["qty_artists"]) == (4, 2)


def test_with_as_many_in_two_years_it_is_the_first(load, home, file_db, execute):
    load(11, 12, 13)
    execute("UPDATE artist_masters SET year = 0")
    execute("UPDATE collection_items SET year_released = CASE id_release WHEN 11 THEN 1985 WHEN 12 THEN 1971 ELSE 0 END")

    found = home.cards(file_db, DAY)["year"]

    assert (found["year"], found["qty"], found["qty_all"]) == (1971, 1, 3)


def test_a_card_without_an_answer_is_left_out(load, client, execute):
    load(14)
    execute("DELETE FROM artist_masters")
    execute("DELETE FROM release_credits")
    execute("DELETE FROM release_track_artists")
    execute("UPDATE collection_items SET year_released = 0, date_added = NULL")

    page = client.get("/").text

    assert list(cards(page)) == ["Out of your collection"]
    assert "None" not in page.partition('id="today"')[2]


def test_the_page_is_worked_out_once_until_the_collection_or_the_day_changes(load, client, web, home, execute, monkeypatch):
    load(14)
    asked = []
    work_out = home.cards
    monkeypatch.setattr(home, "cards", lambda *args: asked.append(args[1]) or work_out(*args))
    monkeypatch.setattr(web, "today", lambda: DAY)

    for _ in range(3):
        client.get("/")
    assert asked == [DAY]
    execute("UPDATE collection_items SET title = 'Another title'")
    assert "Another title" in client.get("/").text and asked == [DAY] * 2
    monkeypatch.setattr(web, "today", lambda: DAY + dt.timedelta(1))
    client.get("/")
    assert asked[2:] == [DAY + dt.timedelta(1)]


def test_what_was_found_is_before_the_sky_and_the_cards(load, client):
    load(12, 14)

    page = client.get("/?q=second").text

    # style.css hides both as long as something is in it
    assert page.index('id="found-records"') < page.index('id="universe"') < page.index('id="today"')
