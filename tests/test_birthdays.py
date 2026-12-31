"""Tests for the albums that turn a round number of years old: the card on the first page, and the list in Years."""

import datetime as dt
import html
import re

import pytest

from db_operations import DBStorage

# A day on which the birthday has its turn, and the day after
DAY = dt.date(2026, 6, 15)
assert DAY.toordinal() % 2 == 0


@pytest.fixture
def execute(app_dir):
    return lambda sql: DBStorage(str(app_dir / "collection.db")).execute_sql(sql)


@pytest.fixture
def it_is(web, monkeypatch):
    return lambda day: monkeypatch.setattr(web, "today", lambda: day)


@pytest.fixture
def shelf(records, execute, it_is):
    """Loads records, each with the year of its music, or None when Discogs does not know that. All were pressed in 1976."""
    it_is(DAY)

    def run(years: dict) -> None:
        records(*[(id_release, [500 + id_release], ["Rock"], []) for id_release in years])
        execute("DELETE FROM release_track_artists")
        execute("DELETE FROM artist_masters")
        execute("UPDATE collection_items SET year_released = 1976, date_added = '2020-01-01T12:00:00-08:00'")
        for id_release, year in years.items():
            if year:
                execute(f"UPDATE collection_items SET id_master = {900 + id_release} WHERE id_release = {id_release}")
                execute(f"INSERT INTO artist_masters (id_artist, type, id_master, year) VALUES (501, 'master', {900 + id_release}, {year})")

    return run


@pytest.fixture
def listed(client):
    """The birthdays in Years: the ids of the records by age, in the order of the page."""

    def of() -> list:
        part = client.get("/figures").text.partition('<section id="birthdays"')[2].partition("</section>")[0]
        return [
            (int(re.match(r"\d+", one)[0]), list(dict.fromkeys(int(id_) for id_ in re.findall(r"/collection_item/(\d+)", one))))
            for one in part.split('<h3 class="h5 mt-4">')[1:]
        ]

    return of


@pytest.fixture
def card(client):
    """The last card of Where to today?: its head, the address of its title, its text and where it leads to."""

    def of(address: str = "/") -> tuple:
        part = client.get(address).text.partition('<section id="today"')[2].partition("</section>")[0]
        last = part.split("<li>")[-1]
        return (
            re.search(r'class="today-head">([^<]+)<', last)[1], re.search(r'<h3><a href="([^"]+)"', last)[1],
            html.unescape(re.search(r"</h3>\s*<p>([^<]*)<", last)[1]), re.search(r'class="today-more" href="([^"]+)"', last)[1],
        )

    return of


def test_the_list_has_the_round_ones_by_the_music_and_the_oldest_first(shelf, listed, it_is):
    # Of 6 only the pressing is known, which would turn 50. The others were pressed in 1976 as well
    shelf({1: 2001, 2: 1976, 3: 1926, 4: 1951, 5: 1977, 6: None, 7: 1986, 8: 2026, 9: 1976})

    found = listed()

    assert [(age, sorted(ids)) for age, ids in found] == [(100, [3]), (75, [4]), (50, [2, 9]), (25, [1])]
    it_is(dt.date(2027, 1, 1))
    assert listed() == [(50, [5])]


def test_an_album_is_there_once_whatever_the_pressings(shelf, listed, execute):
    shelf({1: 1976, 2: 1976})
    execute("UPDATE collection_items SET id_master = 901")

    [(age, ids)] = listed()

    assert age == 50 and len(ids) == 1


def test_the_card_takes_turns_with_the_year_of_the_music(shelf, card, client, it_is):
    shelf({id_: 1976 for id_ in range(1, 9)})

    seen = set()
    for days in range(12):
        it_is(DAY + dt.timedelta(days))
        head, address, text, more = card()
        if days % 2:
            assert head == "When your music is from"
            continue
        assert head == "Turns 50 this year" and more == "/figures#birthdays"
        assert re.fullmatch(r"By .+, from 1976\.", text)
        assert client.get(address).status_code == 200
        seen.add(address)
    assert len(seen) > 1


def test_the_card_is_the_same_all_day_and_no_other_part_has_its_album(shelf, card, client, execute, it_is):
    shelf({id_: 1976 for id_ in range(1, 9)})
    # Three have just come in, so those are in Just in
    execute(f"UPDATE collection_items SET date_added = '{DAY}T12:00:00-08:00' WHERE id_release IN (1, 2, 3)")

    for days in range(0, 12, 2):
        it_is(DAY + dt.timedelta(days))
        _, address, _, _ = card()
        for another in range(1, 9):
            page = client.get(f"/?another={another}").text
            assert card(f"/?another={another}")[1] == address
            assert len(re.findall(rf'<h3[^>]*><a href="{address}"', page)) == 1


def test_a_year_without_birthdays_shows_nothing(shelf, card, client):
    shelf({1: 1977, 2: None, 3: 1986})

    assert card()[0] == "When your music is from"
    page = client.get("/figures").text
    assert 'id="birthdays"' not in page and "Birthdays" not in page
