"""Tests for the trip through time: which record stands for a year, where you are, and the card on the first page."""

import html
import re

import pytest

from db_operations import DBStorage

POST = {"X-Groove-Atlas": "1"}


@pytest.fixture
def shelf(records, app_dir):
    """Loads records. Each is an id, its artists, the year of its music, and maybe that of its pressing and how many people have it."""
    file = app_dir / "trip.yml"
    file.unlink(missing_ok=True)

    def run(*rows: tuple) -> None:
        records(*[(row[0], row[1], ["Rock"], []) for row in rows])
        db = DBStorage(str(app_dir / "collection.db"))
        db.execute_sql("DELETE FROM artist_masters")
        for id_release, _, year, *more in rows:
            pressed, qty_has = [*more, *(year, 1)[len(more):]]
            db.execute_sql(f"UPDATE collection_items SET id_master = {900 + id_release}, year_released = {pressed} WHERE id_release = {id_release}")
            db.execute_sql(f"INSERT INTO artist_masters (id_artist, type, id_master, year, qty_has) VALUES (500, 'master', {900 + id_release}, {year}, {qty_has})")

    yield run
    file.unlink(missing_ok=True)


@pytest.fixture
def ten(shelf):
    """Ten years with a record each, from 1965, with none in 1970."""
    shelf(*[(id_, [500 + id_], 1964 + id_ + (id_ > 5)) for id_ in range(1, 11)])


@pytest.fixture
def shown(client):
    """What a page of the trip says: the year, its record, and the words of the buttons."""

    def of(address: str = "/trip", answer=None) -> tuple:
        page = (answer or client.get(address)).text
        year = int(re.search(r'class="trip-year">(\d+)<', page)[1])
        record = int(re.search(r'<h2><a href="/collection_item/(\d+)"', page)[1])
        buttons = re.search(r'<p class="pills">(.*?)</p>', page, re.S)[1]
        return year, record, [html.unescape(text) for text in re.findall(r">([^<>]+)</a>", buttons)]

    return of


def on_the_shelf(page: str) -> dict:
    """The record for each year on the shelf."""
    return {int(year): int(title) for year, title in re.findall(r'title="(\d+): Record (\d+)', page.partition('class="trip-shelf"')[2])}


def test_there_is_one_record_for_each_year_that_has_one(ten, client, shown):
    page = client.get("/trip").text

    assert on_the_shelf(page) == {1965: 1, 1966: 2, 1967: 3, 1968: 4, 1969: 5, 1971: 6, 1972: 7, 1973: 8, 1974: 9, 1975: 10}
    assert shown() == (1965, 1, ["On to 1966"]) and "0 of 10 years behind you." in page
    # Over the year without one
    assert shown("/trip?year=1969")[2] == ["On to 1971"]
    # Every decade has ten places, also those without a record
    assert page.partition('class="trip-shelf"')[2].count("<li>") == 20


def test_a_pressing_from_the_year_itself_goes_first_and_then_what_most_people_have(shelf, client, shown):
    shelf(
        (1, [501], 1960, 1960, 5), (2, [502], 1960, 1960, 50), (3, [503], 1960, 2020, 900),
        *[(id_, [500 + id_], 1960 + id_) for id_ in range(4, 13)],
    )

    assert shown() == (1960, 2, ["On to 1964", "Another one from 1960"])
    # The others in their order, and then the first again
    seen = [shown(f"/trip?year=1960&another={another}")[1] for another in range(4)]
    assert seen == [2, 1, 3, 2]
    assert shown()[1] == 2


def test_no_artist_is_there_twice_while_another_could_be(shelf, client):
    shelf(
        # 1960 has a choice, and 1961 only has the same artist
        (1, [501], 1960, 1960, 50), (2, [502], 1960, 1960, 5), (3, [501], 1961),
        # 1962 has nobody else, and goes before "Various"
        (4, [501], 1962), (5, [194], 1962, 1962, 900), (6, [194], 1963),
        *[(id_, [500 + id_], 1960 + id_) for id_ in range(7, 14)],
    )

    found = on_the_shelf(client.get("/trip").text)

    assert (found[1960], found[1961], found[1962], found[1963]) == (2, 3, 4, 6)


def test_where_you_are_is_there_again_after_a_load(ten, load, client, shown, app_dir):
    answer = client.post("/trip", data={"year": 1967}, headers=POST)

    assert shown(answer=answer)[:2] == (1967, 3) and answer.headers["HX-Replace-Url"] == "/trip"
    assert (app_dir / "trip.yml").read_text().splitlines()[-1] == "- {year: 1967}"
    assert shown()[0] == 1967 and "2 of 10 years behind you." in client.get("/trip").text
    # Looking at another year keeps nothing
    assert shown("/trip?year=1972")[0] == 1972 and shown()[0] == 1967
    content = (app_dir / "trip.yml").read_bytes()
    from app_explorer.tasks import discogs_etl

    discogs_etl.run()
    assert (app_dir / "trip.yml").read_bytes() == content


def test_a_year_that_is_gone_leads_to_the_next_one(ten, client, shown, app_dir):
    client.post("/trip", data={"year": 1967}, headers=POST)
    DBStorage(str(app_dir / "collection.db")).execute_sql("UPDATE artist_masters SET year = 1964 WHERE id_master = 903")
    assert shown()[0] == 1968
    client.post("/trip", data={"year": 3000}, headers=POST)
    assert shown()[0] == 1975


def test_the_end_says_so_and_begins_again(ten, client, shown):
    client.post("/trip", data={"year": 1975}, headers=POST)

    assert "This is the end of your trip." in client.get("/trip").text
    assert shown() == (1975, 10, ["Begin again in 1965"])


def test_the_card_on_the_first_page_is_only_there_on_the_way(ten, client):
    def card() -> str | None:
        return (re.findall(r'id="trip-card".*?<h2>([^<]+)<', client.get("/").text, re.S) or [None])[0]

    assert card() is None
    for year, says in ((1966, "You are in 1966"), (1974, "You are in 1974"), (1975, None), (1965, None)):
        client.post("/trip", data={"year": year}, headers=POST)
        assert card() == says


@pytest.mark.parametrize("content", ["- {year: soon}", "year: 1967", "- {year: 1967}\n- {year: 1968}", "- [", "- 1967"])
def test_a_file_that_cannot_be_read_says_so_and_starts_nothing(ten, client, app_dir, content):
    (app_dir / "trip.yml").write_text(content)

    assert "<code>trip.yml</code> cannot be used." in client.get("/trip").text
    assert client.get("/").status_code == 200 and 'id="trip-card"' not in client.get("/").text
    answer = client.post("/trip", data={"year": 1967}, headers=POST)
    assert "does not keep that you are here" in answer.text and answer.headers["HX-Replace-Url"] == "/trip?year=1967"
    assert (app_dir / "trip.yml").read_text() == content


def test_a_file_that_cannot_be_written_says_so(ten, client, web, monkeypatch):
    def fail(*args):
        raise PermissionError("no")

    monkeypatch.setattr(web, "go_to_year", fail)

    assert "cannot be written" in client.post("/trip", data={"year": 1967}, headers=POST).text


def test_with_fewer_than_ten_years_there_is_no_trip(shelf, client):
    shelf(*[(id_, [500 + id_], 1960 + id_) for id_ in range(1, 10)])

    page = client.get("/trip")
    assert page.status_code == 200 and "A trip needs music from 10 different years or more" in page.text
    assert 'id="to-trip"' not in client.get("/figures").text
    assert '<a href="/trip"' not in client.get("/songs").text


def test_it_is_a_tab_of_play(ten, client):
    assert '<a href="/trip"' in client.get("/songs").text.partition('class="part-tabs"')[2].partition("</nav>")[0]


def test_years_leads_to_the_trip(ten, client):
    link = re.compile(r'<section id="to-trip".*?<a class="pill" href="([^"]+)">([^<]+)<', re.S)

    assert link.search(client.get("/figures").text).groups() == ("/trip", "Begin in 1965")
    client.post("/trip", data={"year": 1967}, headers=POST)
    assert link.search(client.get("/figures").text)[2] == "Go on in 1967"
