"""Tests for the page that looks back on a year, and for the way to it on the first page."""

import datetime as dt
import html
import re

import pytest

from db_operations import DBStorage

DAY = dt.date(2026, 12, 20)


@pytest.fixture
def execute(app_dir):
    return lambda sql: DBStorage(str(app_dir / "collection.db")).execute_sql(sql)


@pytest.fixture
def shelf(records, execute, web, monkeypatch):
    """Loads records, each with the day it was added, without who else is on all made-up records. It is `DAY`."""
    monkeypatch.setattr(web, "today", lambda: DAY)

    def run(*rows: tuple) -> None:
        records(*[row[1:] for row in rows])
        for day, id_release, *_ in rows:
            execute(f"UPDATE collection_items SET date_added = '{day}T12:00:00-08:00' WHERE id_release = {id_release}")
        execute("DELETE FROM release_track_artists")

    return run


@pytest.fixture
def read(client):
    """The text of each part of the page of a year, by its id."""

    def of(year: int = 2026) -> dict:
        answer = client.get(f"/figures/year/{year}")
        assert answer.status_code == 200
        parts = re.findall(r'<section id="([a-z-]+)">(.*?)</section>', answer.text, re.S)
        return {id_: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", text))).strip() for id_, text in parts}

    return of


# From 2024 and 2025: two by 501, one by 502 and one by 503
OLD = (
    ("2024-03-01", 1, [501], ["Rock"], [601]), ("2024-04-01", 2, [501], ["Rock"], []),
    ("2025-02-01", 3, [502], ["Rock"], [602]), ("2025-03-01", 4, [503], ["Rock"], [603]),
)
# From 2026: 5 ties 504 to all three, 6 and 7 have what is new
NEW = (
    ("2026-01-10", 5, [504], ["Rock"], [601, 602, 603]), ("2026-01-20", 6, [505], ["Dub", "Rock"], []),
    ("2026-05-01", 7, [505, 501], ["Ska"], [602]), ("2026-05-02", 8, [504], ["Dub"], [601]), ("2026-11-01", 9, [501], ["Rock"], []),
)


def test_each_part_tells_its_part_of_the_story(shelf, read):
    shelf(*OLD, *NEW)
    parts = read()

    assert parts["came-in"].startswith("2026 brought you 5 albums so far")
    assert re.findall(r"(\d+)? ?(Jan|May|Nov|Dec)", parts["came-in"]) == [("2", "Jan"), ("2", "May"), ("1", "Nov"), ("", "Dec")]
    assert parts["new-artists"].startswith("2 artists were new to your shelf")
    assert "Player 504" in parts["new-artists"] and "Player 505" in parts["new-artists"] and "Player 501" not in parts["new-artists"]
    assert re.sub(" ,", ",", parts["new-styles"]).startswith("Your first Dub and Ska")
    assert parts["tied"].startswith("One record brought 3 artists together Record 5")
    assert "Player 502 by Player 602" in parts["tied"]


def test_a_tie_that_was_there_does_not_count_again(shelf, app_dir):
    from app_explorer.analytics.tuner import Tuner
    from app_explorer.analytics.year_in_records import Year

    # 504 was tied to 501 and 502 the year before, so 6 ties only 503 and that is not enough
    shelf(*OLD, ("2025-06-01", 5, [504], ["Rock"], [601, 602]), *[("2026-01-10", 6 + i, [504], ["Rock"], [601, 602, 603]) for i in range(5)])
    file_db = str(app_dir / "collection.db")

    assert Year(file_db, Tuner(file_db).records(), 2026).tied() is None
    assert [one["name"] for one in Year(file_db, Tuner(file_db).records(), 2025).tied()["to"]] == ["Player 501", "Player 502"]


def test_who_wrote_or_designed_ties_nobody(shelf, read, execute):
    shelf(*OLD, *NEW)
    execute("UPDATE release_credits SET role = 'Written-By, Artwork'")

    assert "tied" not in read()


def test_various_is_no_new_artist_and_ties_nobody(shelf, read, execute):
    shelf(*OLD, *[("2026-02-01", 5 + i, [506], ["Rock"], [601, 602, 603]) for i in range(5)])
    execute("UPDATE release_artists SET id_artist = 194 WHERE id_artist = 506")

    parts = read()
    assert "new-artists" not in parts and "tied" not in parts


def test_an_album_counts_once_in_the_year_of_its_first_copy(shelf, read, execute):
    shelf(*OLD, *NEW)
    execute("UPDATE collection_items SET id_master = 900 WHERE id_release IN (1, 9)")

    assert read()["came-in"].startswith("2026 brought you 4 albums")
    # Fewer than five, so there is no more to tell
    assert set(read()) == {"came-in"}


def test_the_galaxy_is_the_one_that_got_a_larger_part_than_the_year_before(shelf, read, execute):
    from app_explorer.missing import SQL_ALBUM

    shelf(*OLD, *NEW)
    execute("DELETE FROM album_place")
    execute("DELETE FROM galaxy")
    # Half of 2025 was in 2, and four of the five of 2026 are
    execute(f"INSERT INTO album_place (id_album, id_release, id_galaxy, id_group, is_outsider) SELECT id_album, id_release, IF(id_release IN (3, 5, 6, 7, 8), 2, 1), 1, false FROM {SQL_ALBUM}")
    for galaxy, name in ((1, "One"), (2, "Two")):
        execute(f"INSERT INTO galaxy (id_galaxy, names_artist, names_style, qty_albums) VALUES ({galaxy}, ['{name}'], ['Rock'], 5)")
        execute(f"INSERT INTO galaxy (id_galaxy, id_group, names_artist, names_style, qty_albums) VALUES ({galaxy}, 1, ['{name}'], ['Rock'], 5)")

    assert read()["galaxy"].startswith("Around Two grew the most 80% of what came in is in this galaxy , against 50% the year before.")
    # Nothing of the year before to compare with
    assert "galaxy" not in read(2025) and "galaxy" not in read(2024)


def test_the_music_and_the_birthdays_go_by_the_year_of_the_music(shelf, read, execute):
    shelf(*OLD, *NEW)
    execute("DELETE FROM artist_masters")
    years = {1: 1952, 2: 1977, 5: 1977, 6: 2002, 7: 2020, 8: 1978}
    for id_release, year in years.items():
        execute(f"UPDATE collection_items SET id_master = {900 + id_release} WHERE id_release = {id_release}")
        execute(f"INSERT INTO artist_masters (id_artist, type, id_master, year) VALUES (501, 'master', {900 + id_release}, {year})")
    # Of 9 only the year of the pressing is known
    execute("UPDATE collection_items SET year_released = 1927 WHERE id_release = 9")
    parts = read()

    assert parts["oldest-newest"].startswith("From 1977 to 2020") and "Record 5" in parts["oldest-newest"] and "Record 7" in parts["oldest-newest"]
    assert re.findall(r"(\d+) years: (\d+) albums?", parts["birthdays"]) == [("75", "1"), ("50", "2"), ("25", "1")]
    assert parts["birthdays"].startswith("In 2027 they have a birthday")


def test_a_year_of_entering_has_no_page(shelf, client, read):
    shelf(*[("2020-05-01", 100 + i, [501], ["Rock"], []) for i in range(20)], ("2020-08-01", 3, [501], ["Rock"], []), ("2022-01-01", 4, [502], ["Rock"], []))

    assert client.get("/figures/year/2020").status_code == 404
    assert client.get("/figures/year/2027").status_code == 404
    # A year without any is there, as it is between two that are
    assert read(2021) == {"came-in": "2021 brought you no albums"}
    links = re.findall(r'href="/figures/year/(\d+)"', client.get("/figures").text)
    assert links == ["2026", "2025", "2024", "2023", "2022", "2021"]


def test_nothing_after_the_start_gives_no_year_at_all(shelf, client, execute):
    shelf(*[("2020-05-01", 100 + i, [501], ["Rock"], []) for i in range(20)])
    assert "/figures/year/" not in client.get("/figures").text + client.get("/").text

    execute("UPDATE collection_items SET date_added = NULL")
    assert "/figures/year/" not in client.get("/figures").text + client.get("/").text


@pytest.mark.parametrize(("day", "year"), [
    ((2026, 11, 30), None), ((2026, 12, 1), 2026), ((2026, 12, 31), 2026), ((2027, 1, 1), 2026), ((2027, 1, 31), 2026), ((2027, 2, 1), None),
])  # fmt: skip
def test_the_first_page_leads_to_it_in_december_and_january(shelf, web, client, monkeypatch, day, year):
    shelf(*OLD, *NEW)
    monkeypatch.setattr(web, "today", lambda: dt.date(*day))
    part = client.get("/").text.partition('<section id="year-card"')[2].partition("</section>")[0]

    assert re.findall(r'href="/figures/year/(\d+)"', part) == ([str(year)] if year else [])
    if year:
        assert "5 albums came in" in part and ("so far" in part) == (day[0] == 2026)


def test_a_year_without_albums_is_not_on_the_first_page(shelf, client):
    shelf(*OLD)
    assert 'id="year-card"' not in client.get("/").text


def test_a_year_that_is_over_does_not_say_so_far(shelf, read):
    shelf(*OLD, *NEW)
    assert "so far" not in read(2025)["came-in"]


def test_every_link_opens(shelf, client):
    shelf(*OLD, *NEW)
    page = client.get("/figures/year/2026").text.partition("<main")[2].partition("</main>")[0]
    links = {html.unescape(link).partition("#")[0] for link in re.findall(r'href="(/[^"]*)"', page) if not link.startswith("/static/")}

    assert {"/artist/504", "/collection_item/5", "/figures/year/2024", "/figures?added=2026"} <= links
    assert all(client.get(link).status_code == 200 for link in links)


def test_it_opens_before_a_load_divided_the_albums(shelf, read, execute):
    shelf(*OLD, *NEW)
    execute("DROP TABLE album_place")

    assert "new-artists" in read() and "galaxy" not in read()
