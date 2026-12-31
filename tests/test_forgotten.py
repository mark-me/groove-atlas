"""Tests for the record on the first page that may be forgotten."""

import datetime as dt
import re

import pytest

from db_operations import DBStorage

DAY = dt.date(2026, 12, 31)


@pytest.fixture
def execute(app_dir):
    return lambda sql: DBStorage(str(app_dir / "collection.db")).execute_sql(sql)


@pytest.fixture
def shelf(records, execute, web, monkeypatch):
    """Loads these records, and says which of them are outsiders. It is the day `DAY`."""
    from app_explorer.missing import SQL_ALBUM

    monkeypatch.setattr(web, "today", lambda: DAY)

    def run(*rows: tuple, outsiders: tuple = ()) -> None:
        records(*[(*row, []) for row in rows])
        listed = ", ".join(map(str, outsiders)) or "NULL"
        execute("DELETE FROM album_place")
        execute(f"INSERT INTO album_place (id_album, is_outsider) SELECT id_album, id_release IN ({listed}) FROM {SQL_ALBUM}")

    return run


@pytest.fixture
def able(web, app_dir):
    """The records that can be it, with the names of their reasons."""
    from app_explorer.analytics.forgotten import Forgotten
    from app_explorer.analytics.tuner import Tuner

    file_db = str(app_dir / "collection.db")
    return lambda: {id_: set(one["reasons"]) for id_, one in Forgotten(file_db).all(Tuner(file_db).records(), DAY).items()}


def part(page: str) -> str:
    return page.partition('<section id="forgotten"')[2].partition("</section>")[0]


def shown(page: str) -> int | None:
    found = re.search(r'<h3><a href="/collection_item/(\d+)">', part(page))
    return int(found[1]) if found else None


# Two by 501, and as many of a style that is not rare
COMMON = (1, [501], ["Rock"]), (2, [501], ["Rock"]), (3, [502], ["Rock"]), (4, [502], ["Rock"])


def test_each_reason_is_true(shelf, able):
    shelf(*COMMON, (5, [503], ["Rock"]), (6, [501], ["Polka"]), (7, [502], ["Rock"]), (8, [504], ["Polka"]), outsiders=(7, 8))

    # One reason is enough, as fewer than seven have two
    assert able() == {5: {"only"}, 6: {"style"}, 7: {"outsider"}, 8: {"only", "outsider", "style"}}


def test_with_seven_that_have_two_reasons_one_is_not_enough(shelf, able):
    seven = [(10 + i, [510 + i], ["Rock"]) for i in range(7)]
    shelf(*COMMON, (5, [503], ["Rock"]), *seven, outsiders=tuple(range(10, 17)))

    assert able() == {id_: {"only", "outsider"} for id_ in range(10, 17)}


def test_a_style_on_three_albums_is_not_rare(shelf, able):
    shelf(*COMMON, *[(5 + i, [501], ["Polka"]) for i in range(3)])

    assert able() == {}


def test_a_group_named_after_someone_you_have_more_of_is_not_the_only_one(shelf, able, execute):
    shelf(*COMMON, (5, [503], ["Rock"]))
    execute("UPDATE artist SET name_artist = 'The Player 501 Quintet' WHERE id_artist = 503")
    execute("INSERT INTO artist_members (id_artist, id_member, name_member) VALUES (503, 501, 'Player 501')")

    assert able() == {}


def test_it_is_there_for_three_years_by_the_first_copy(shelf, able, execute):
    shelf(*COMMON, (5, [503], ["Rock"]), (6, [504], ["Rock"]), (7, [505], ["Rock"]), (8, [505], ["Rock"]))
    # 7 and 8 are two pressings of one album
    execute("UPDATE collection_items SET id_master = 900 WHERE id_release IN (7, 8)")
    for id_release, day in ((5, "2023-12-31"), (6, "2024-01-01"), (7, "2025-06-01"), (8, "2019-06-01")):
        execute(f"UPDATE collection_items SET date_added = '{day}T00:00:00-08:00' WHERE id_release = {id_release}")

    assert set(able()) == {5, 8}


def test_the_page_says_why(shelf, client, monkeypatch):
    from app_explorer.analytics import home

    shelf(*COMMON, (8, [504], ["Polka"]), outsiders=(8,))
    # The card has another record that day
    monkeypatch.setattr(home.Today, "record", lambda self, records, day: records[1] | {"added": None})

    text = part(client.get("/").text)
    assert "When did you last play this one?" in text
    assert re.findall(r"<li>(.*?)</li>", text) == [
        "On your shelf since 1 January 2020", "Your only album by Player 504",
        "No other album of yours is really close to it", "Hardly any other Polka on your shelf",
    ]
    # There is no other to ask for
    assert "Another one" not in text


def test_it_is_another_than_the_card_has_and_the_same_all_day(shelf, client, web, monkeypatch):
    shelf(*[(10 + i, [510 + i], ["Rock"]) for i in range(5)])

    seen = set()
    for days in range(12):
        monkeypatch.setattr(web, "today", lambda days=days: DAY + dt.timedelta(days))
        page = client.get("/").text
        card = re.search(r'<h3><a href="/collection_item/(\d+)"', page.partition('<section id="today"')[2])
        assert shown(page) == shown(client.get("/").text) != int(card[1])
        seen.add(shown(page))
    assert len(seen) > 1


def test_another_one_is_never_the_same(shelf, client):
    shelf(*[(10 + i, [510 + i], ["Rock"]) for i in range(5)])
    page = client.get("/").text

    for _ in range(12):
        address = re.search(r'id="another-forgotten" href="([^"#]*)#forgotten"', part(page))[1]
        before, page = shown(page), client.get(address).text
        assert shown(page) not in (None, before)


def test_without_such_a_record_the_part_is_not_there(shelf, client, execute):
    shelf(*COMMON)
    assert shown(client.get("/").text) is None

    # Nor with a collection of less than three years, or without a day
    shelf(*COMMON, (5, [503], ["Polka"]))
    execute("UPDATE collection_items SET date_added = '2025-01-01T00:00:00-08:00' WHERE id_release = 5")
    assert 'id="forgotten"' not in client.get("/").text
    execute("UPDATE collection_items SET date_added = NULL")
    assert 'id="forgotten"' not in client.get("/").text


def test_it_needs_no_division_in_galaxies(shelf, able, execute, client):
    shelf(*COMMON, (5, [503], ["Polka"]))
    execute("DROP TABLE album_place")

    assert able() == {5: {"only", "style"}}
    assert client.get("/").status_code == 200
