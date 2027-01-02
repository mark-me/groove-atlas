"""Tests for how the collection grew: its start, the years after it, and the page that shows them."""

import re
from collections import Counter
from datetime import date, timedelta

import pytest

from db_operations import DBStorage

DAY = date(2020, 1, 1)


@pytest.fixture
def growth(app_dir):
    from app_explorer.analytics import growth

    return growth


@pytest.fixture
def grown(records, app_dir):
    """Twenty albums at the start, all but two in galaxy 4, and 32 later on: 2 in 2020 and 30 in 2022, most in galaxy 7."""
    records(*((3000 + n, [100 + n], ["Bop"], []) for n in range(52)))
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DELETE FROM collection_items WHERE id_release < 3000")
    db.execute_sql("DELETE FROM album_place WHERE id_release < 3000")
    db.execute_sql("DELETE FROM galaxy_line")
    db.execute_sql("UPDATE album_place SET id_group = 1, place = id_release, is_outsider = false, id_galaxy = CASE WHEN id_release < 3018 OR id_release IN (3020, 3022, 3023) THEN 4 ELSE 7 END")
    db.execute_sql("UPDATE album_place SET id_galaxy = NULL, id_group = NULL, place = NULL WHERE id_release = 3051")
    db.execute_sql("""UPDATE collection_items SET date_added = CASE WHEN id_release < 3020 THEN '2020-03-01T00:00:00-08:00'
        WHEN id_release < 3022 THEN '2020-06-01T00:00:00-08:00' ELSE '2022-0' || (1 + id_release % 9) || '-01T00:00:00-08:00' END""")
    db.execute_sql("DELETE FROM galaxy")
    db.execute_sql("INSERT INTO galaxy VALUES (4, NULL, ['Ann', 'Bob'], ['Bop'], 1960, 1962, 21), (7, NULL, ['Max', 'Lee'], ['Dub'], 1970, 1971, 30)")
    db.execute_sql("INSERT INTO galaxy BY NAME SELECT * REPLACE (1 AS id_group) FROM galaxy")
    return db


def plain(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).strip()


def stars(page: str, class_name: str = "") -> set:
    found = re.findall(r'<a (?:class="([^"]*)" )?href="/galaxies\?album=(\d+)[^"]*" data-star="\d+"(?: data-step="\d+")?(?: class="([^"]*)")?', page)
    return {int(id_) for before, id_, after in found if class_name in f"{before} {after}"}


def names(page: str) -> list:
    return [plain(name) for name in re.findall(r'class="universe-name"[^>]*>(.*?)</a>', page, re.DOTALL)]


def after(*days: int) -> list:
    return [DAY + timedelta(days=n) for n in days]


def test_days_with_many_records_are_entering_until_the_last_one(growth):
    assert growth.entered_until(after(*[0] * 25, 3, *[40] * 30, 50)) == DAY + timedelta(days=40)
    assert growth.entered_until(after(*range(60))) is None
    assert growth.entered_until([]) is None


def test_many_records_at_once_later_on_were_bought(growth):
    bought = [*[0] * 25, *range(100, 200), *[900] * 25]

    assert growth.entered_until(after(*bought)) == DAY


def test_a_period_has_the_albums_of_its_year_and_the_first_those_of_the_start(growth):
    added = dict(enumerate(after(*[0] * 20, *range(10, 810, 10))))

    found = growth.periods(added, dict.fromkeys(added, 4) | {99: 5}, DAY)

    assert [p["year"] for p in found] == [None, 2020, 2021, 2022]
    assert found[0]["new"] == {4: 20} and sum(sum(p["new"].values()) for p in found) == 100


def test_with_too_little_after_the_start_there_are_no_periods(growth):
    assert growth.periods(dict(enumerate(after(*[0] * 20, *range(1, 60)))), {}, DAY) == []
    assert growth.periods({}, {}, None) == []


def test_a_galaxy_stands_out_only_when_it_is_clear(growth):
    whole = Counter({1: 50, 2: 50})

    assert growth.grew_most(Counter({1: 19, 2: 1}), whole) == 1
    assert growth.grew_most(Counter({1: 11, 2: 9}), whole) is None
    assert growth.grew_most(Counter({1: 4}), Counter({1: 4, 2: 96})) is None
    assert growth.grew_most(Counter(), whole) is None


def test_what_turned_is_the_start_next_to_all_after_it(growth):
    found = [{"year": None, "new": Counter({1: 8, 2: 2})}, {"year": 2021, "new": Counter({1: 1, 2: 4})}, {"year": 2022, "new": Counter({2: 5})}]

    assert growth.turned(found) == [(2, 20, 90), (1, 80, 10)]
    assert growth.turned(found[1:]) == [] and growth.turned([]) == []


def test_a_year_shows_what_there_was_by_then(grown, client):
    page = client.get("/galaxies?until=2020").text

    assert stars(page, "is-new") == {3020, 3021}
    assert stars(page, "is-later") == set(range(3022, 3052))
    assert stars(page) == set(range(3000, 3052))
    assert names(page) == ["Around Max &amp; Lee 3 albums, 1 new", "Around Ann &amp; Bob 19 albums, 1 new"] or names(page)[::-1] == ["Around Max &amp; Lee 3 albums, 1 new", "Around Ann &amp; Bob 19 albums, 1 new"]
    assert "2020: 2 new, 22 albums by then." in plain(page.partition('id="universe-step"')[2].partition("</p>")[0].partition(">")[2])
    # The lines are of all albums together
    assert "universe-lines" not in page


def test_the_page_says_what_changed_and_which_galaxy_stands_out(grown, client):
    page = client.get("/galaxies?until=2019").text

    assert "“Around Max &amp; Lee” was 10% of your albums at the start, and 90% of those that came later. “Around Ann &amp; Bob” was 90%" in plain(page.partition('id="universe-turned"')[2].partition("</p>")[0].partition(">")[2])
    assert stars(page, "is-new") == set(range(3000, 3020))
    assert 'aria-valuetext="At the start: 20 albums' in page


def test_the_numbers_of_the_years_add_up_to_the_universe_and_to_figures(grown, client):
    page = client.get("/galaxies?until=2022").text
    steps = [plain(step) for step in re.findall(r'<li data-number="\d+">\s*<p>(.*?)</p>', page, re.DOTALL)]
    per_year = {int(year): int(new) for step in steps for year, new in re.findall(r"^(\d{4}): (\d+) new", step)}

    assert [step[:13] for step in steps] == ["At the start:", "2020: 2 new, ", "2021: no new,", "2022: 30 new,"]
    assert "52 albums by then" in steps[-1] and not stars(page, "is-later")
    assert "In no galaxy" in page
    assert per_year[2022] == len(set(re.findall(r'/collection_item/(\d+)', client.get("/figures?added=2022").text.partition("Added in 2022")[2])))
    assert 'href="/figures?added=2022"' in page and 'href="/figures?added=2019"' not in page


@pytest.mark.parametrize(("asked", "number"), [("1900", 2019), ("3000", 2022)])
def test_a_year_that_is_not_there_is_the_closest(grown, client, asked, number):
    assert f'value="{number}" aria-label="Year"' in client.get(f"/galaxies?until={asked}").text


def test_there_is_a_button_only_with_enough_after_the_start_and_nothing_chosen(grown, client):
    assert 'id="universe-years" href="/galaxies?until=2019"' in client.get("/galaxies").text
    for address in ("/galaxies?galaxy=4", "/galaxies?album=3000", "/galaxies?artist=Player+100"):
        page = client.get(f"{address}&until=2020").text
        assert 'id="universe-years"' not in page and 'id="universe-until"' not in page

    grown.execute_sql("UPDATE collection_items SET date_added = '2020-03-01T00:00:00-08:00' WHERE id_release < 3030")
    page = client.get("/galaxies?until=2020").text
    assert 'id="universe-years"' not in page and 'id="universe-until"' not in page


def test_an_album_without_a_day_was_there_at_the_start(growth):
    added = dict(enumerate(after(*range(0, 800, 10))))

    found = growth.periods(added, dict.fromkeys(added, 4) | {99: 5}, None)

    assert found[0] == {"year": None, "new": {5: 1}}


def test_a_loose_album_without_a_day_was_there_at_the_start_too(grown, client):
    grown.execute_sql("UPDATE collection_items SET date_added = NULL WHERE id_release = 3051")
    assert 3051 not in stars(client.get("/galaxies?until=2020").text, "is-later")
