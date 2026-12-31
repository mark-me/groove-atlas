"""Tests for where the artists come from: what Wikidata is asked, how a load bears its silence, and the map."""

import json
import re

import pytest
import requests

ALTON = {"place": "Q1", "placeLabel": "Alton", "at": "Point(-90.18 38.89)", "country": "US"}
LONDON = {"place": "Q84", "placeLabel": "London", "at": "Point(-0.12 51.5)", "country": "GB"}
FRANCE = {"place": "Q142", "placeLabel": "France", "at": "Point(2 47)", "own": "FR", "country": "FR"}
# What the made-up Wikidata knows of the artists of the made-up Discogs
KNOWN = {1: [{"how": "formed"} | LONDON], 3: [{"how": "born"} | ALTON], 5: [{"how": "citizen"} | FRANCE]}


def _row(id_artist: int, found: dict) -> dict:
    row = found | {"discogs": str(id_artist), "item": f"http://www.wikidata.org/entity/Q{900 + id_artist}"}
    row["place"] = "http://www.wikidata.org/entity/" + found["place"]
    return {name: {"type": "literal", "value": value} for name, value in row.items()}


class Answer:
    """What `requests` gives back."""

    def __init__(self, content, status: int = 200) -> None:
        self.content, self.status = content, status

    def raise_for_status(self) -> None:
        if self.status >= 400:
            raise requests.HTTPError(str(self.status))

    def json(self):
        if isinstance(self.content, str):
            raise requests.JSONDecodeError("no JSON", self.content, 0)
        return self.content


@pytest.fixture
def wikidata(app_dir, monkeypatch):
    """A Wikidata of its own, that keeps what it was asked. `answers` can be changed to let it fail."""
    from app_explorer.discogs_extractor import extractor_wikidata

    class Wikidata:
        asked = []
        known = KNOWN

        def answers(self, numbers: list) -> Answer:
            return Answer({"results": {"bindings": [_row(id_, row) for id_ in numbers for row in self.known.get(id_, [])]}})

        def numbers(self) -> list:
            return [_numbers(one["data"]["query"]) for one in self.asked]

    made_up = Wikidata()
    made_up.asked = []

    def post(address, **sent):
        if address != extractor_wikidata.ADDRESS:
            return Answer({})  # The message that a load is done
        made_up.asked.append({"address": address} | sent)
        return made_up.answers(_numbers(sent["data"]["query"]))

    monkeypatch.setattr(extractor_wikidata.requests, "post", post)
    monkeypatch.setattr(extractor_wikidata.time, "sleep", lambda seconds: None)
    return made_up


def _numbers(question: str) -> list:
    return [int(number) for number in re.findall(r'"(\d+)"', question.partition("}")[0])]


@pytest.fixture
def turned_on(settings):
    settings(places="wikidata")
    return settings


def _data(page: str) -> dict:
    return json.loads(re.search(r'<script type="application/json" id="places-data">(.*?)</script>', page, re.S)[1])


def test_nothing_is_asked_without_the_switch(load, client, wikidata, query):
    load(11, 13, 14)
    client.get("/places")
    client.get("/artist/1")

    assert wikidata.asked == []
    assert query("SELECT * FROM artist_place") == []


def test_only_the_numbers_of_the_artists_and_the_name_of_the_app_are_sent(load, wikidata, turned_on):
    turned_on(url="http://my-server:5000", ntfy_url="https://ntfy.sh/secret-topic")
    # 17 is by Various, 18 by No Artist: nobody to look up
    load(11, 13, 14, 17, 18)

    from app_explorer.discogs_extractor.extractor_places import QUERY
    from app_explorer.discogs_extractor.extractor_wikidata import ADDRESS, AGENT

    (sent,) = wikidata.asked
    assert sent["address"] == ADDRESS
    assert sent["data"] == {"query": QUERY % '"1" "3" "4" "5"'}
    assert sent["headers"] == {"User-Agent": AGENT, "Accept": "application/sparql-results+json"}
    assert re.fullmatch(r"GrooveAtlas/\S+ \(https://github\.com/mark-me/groove-atlas\)", AGENT)
    assert set(sent) == {"address", "data", "headers", "timeout"}


def test_many_artists_are_asked_in_parts(load, wikidata, turned_on, monkeypatch):
    monkeypatch.setattr("app_explorer.discogs_extractor.extractor_places.ETLPlaces.AT_ONCE", 3)

    load(11, 13, 14)

    assert wikidata.numbers() == [[1, 3, 4], [5]]


def test_the_next_load_asks_only_for_who_is_new_or_was_asked_long_ago(load, wikidata, turned_on, app_dir):
    from db_operations import DBStorage

    load(11, 13)
    load(11, 13, 14)
    assert wikidata.numbers() == [[1, 3, 4], [5]]

    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("UPDATE artist_place SET dt_asked = dt_asked - INTERVAL 200 DAY WHERE id_artist = 3")
    # A load copies the file only
    db.execute_sql("CHECKPOINT")
    load(11, 13, 14)
    assert wikidata.numbers()[2:] == [[3]]


def _refuses(numbers):
    return Answer("Forbidden", 403)


def _is_slow(numbers):
    raise requests.Timeout("too long")


def _is_gone(numbers):
    raise requests.ConnectionError("no way there")


@pytest.mark.parametrize("answers", [
    _refuses, _is_slow, _is_gone,
    lambda numbers: Answer("<html>Busy</html>"),
    lambda numbers: Answer({"something": "else"}),
    lambda numbers: Answer([]),
    lambda numbers: Answer({"results": {"bindings": [{"discogs": {"value": "one"}}]}}),
    lambda numbers: Answer({"results": {"bindings": [{"discogs": {"value": "1"}, "how": {"value": "sold"}}]}}),
])  # fmt: skip
def test_a_load_ends_well_without_wikidata(load, client, wikidata, turned_on, query, monkeypatch, answers):
    from app_explorer.tasks import discogs_etl

    results, run = [], discogs_etl.run
    monkeypatch.setattr(discogs_etl, "run", lambda: results.append(run()))
    monkeypatch.setattr(wikidata, "answers", answers)
    load(11, 13, 14)

    assert results[0]["wikidata_missing"] is True
    assert results[0]["records"] == 3
    assert query("SELECT * FROM artist_place") == []
    assert "The next load asks Wikidata" in client.get("/places").text


def test_the_load_after_a_silence_asks_again(load, wikidata, turned_on, query, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(wikidata, "answers", _is_gone)
        load(11, 13, 14)
    # It tried twice
    assert len(wikidata.asked) == 2

    load(11, 13, 14)

    assert query("SELECT id_artist FROM artist_place ORDER BY id_artist") == [(1,), (3,), (4,), (5,)]


def test_what_came_before_a_silence_is_kept(load, wikidata, turned_on, query, monkeypatch):
    monkeypatch.setattr("app_explorer.discogs_extractor.extractor_places.ETLPlaces.AT_ONCE", 2)
    answers = wikidata.answers
    monkeypatch.setattr(wikidata, "answers", lambda numbers: answers(numbers) if 1 in numbers else _is_gone(numbers))

    load(11, 13, 14)

    assert query("SELECT id_artist FROM artist_place ORDER BY id_artist") == [(1,), (3,)]


def test_turning_it_off_hides_the_places_and_the_next_load_removes_them(load, client, wikidata, turned_on, query):
    load(11, 13, 14)
    assert "Formed in" in client.get("/artist/1").text

    turned_on(places=None)
    assert "Formed in" not in client.get("/artist/1").text
    assert "places-data" not in client.get("/places").text

    load(11, 13, 14)
    assert query("SELECT * FROM artist_place") == []


def test_every_artist_is_on_the_map_or_in_one_of_the_lists(load, client, wikidata, turned_on, app_dir):
    load(11, 13, 14, 17, 18)

    from app_explorer.analytics import Places

    page = client.get("/places").text
    places = _data(page)["places"]
    on_map = {artist["id"] for place in places for artist in place["artists"]}

    assert {place["name"]: [artist["id"] for artist in place["artists"]] for place in places} == {"Alton": [3], "London": [1]}
    assert "1 artist with only a country" in page
    assert "1 artist without a place" in page
    found = Places(file_db=str(app_dir / "collection.db")).all()
    only = {artist["id"] for _, artists in found["only_country"] for artist in artists}
    unknown = {artist["id"] for artist in found["unknown"]}
    assert (on_map, only, unknown) == ({1, 3}, {5}, {4})


def test_a_place_has_its_country_its_artists_and_where_their_records_were_pressed(load, client, wikidata, turned_on):
    load(11, 15)

    (place,) = _data(client.get("/places").text)["places"]

    assert (place["name"], place["country"], place["code"]) == ("London", "United Kingdom", "GB")
    (artist,) = place["artists"]
    assert (artist["name"], artist["how"], artist["qty"], artist["pressed"]) == ("The Duo", "formed", 2, {"": [11], "NL": [15]})
    assert {album["title"] for album in artist["albums"]} == {"First", "Fifth"}


def test_the_page_of_an_artist_says_where_they_come_from(load, client, wikidata, turned_on):
    load(11, 13, 14)

    text = {id_: re.sub(r"<[^>]*>", "", client.get(f"/artist/{id_}").text) for id_ in (1, 3, 4, 5)}

    assert "Formed in London" in text[1]
    assert "Born in Alton" in text[3]
    # A country alone is not a place, and of 4 nothing is known
    assert not any(re.search(r"(Born|Formed) in ", text[id_]) for id_ in (4, 5))
    assert 'href="/places?place=Q1"' in client.get("/artist/3").text


def test_the_page_leads_to_the_switch_when_it_is_off(load, client):
    load(11)

    page = client.get("/places").text

    assert 'href="/config/loading#places"' in page
    assert 'id="places"' in client.get("/config/loading").text


@pytest.mark.parametrize(("rows", "name", "how", "country"), [
    # Where a group was formed comes before anything else, whatever comes first in the answer
    ([{"how": "origin"} | FRANCE, {"how": "formed"} | LONDON], "London", "formed", "GB"),
    ([{"how": "born"} | ALTON, {"how": "citizen"} | FRANCE], "Alton", "born", "US"),
    # Of two the same one each time
    ([{"how": "born"} | LONDON, {"how": "born"} | ALTON], "Alton", "born", "US"),
    # A country is no place to put a dot
    ([{"how": "formed"} | FRANCE], None, None, "FR"),
    ([{"how": "origin"} | LONDON], None, None, "GB"),
    # Without a name in English, or without where it is
    ([{"how": "born"} | ALTON | {"placeLabel": "Q1"}], None, None, "US"),
    ([{"how": "born"} | ALTON | {"at": "http://www.wikidata.org/.well-known/genid/1"}], None, None, "US"),
    ([{"how": "born", "place": "http://www.wikidata.org/.well-known/genid/1"}], None, None, None),
])  # fmt: skip
def test_what_counts_as_the_place_of_an_artist(app_dir, rows, name, how, country):
    from app_explorer.discogs_extractor.extractor_places import place_of

    def address(place: str) -> str:
        return place if place.startswith("http") else f"http://www.wikidata.org/entity/{place}"

    rows = [row | {"item": "http://www.wikidata.org/entity/Q9", "place": address(row["place"])} for row in rows]

    for some in (rows, rows[::-1]):
        found = place_of(some)
        assert (found["name_place"], found["how"], found["country"]) == (name, how, country)


@pytest.mark.parametrize(("name", "code"), [
    ("UK", "GB"), ("US", "US"), ("Netherlands", "NL"), ("Germany", "DE"), ("South Korea", "KR"), ("Czech Republic", "CZ"),
    ("Europe", None), ("UK & Ireland", None), ("Worldwide", None), ("Yugoslavia", None), ("", None), (None, None),
])  # fmt: skip
def test_the_country_of_a_pressing(app_dir, name, code):
    from app_explorer.world import country_of

    assert country_of(name) == code


def test_every_name_of_discogs_leads_to_a_country_of_the_map(app_dir):
    from app_explorer.world import DISCOGS, countries

    assert set(DISCOGS.values()) - set(countries()) == set()


def test_a_place_is_where_it_should_be_on_the_map(app_dir):
    from app_explorer.world import EQUATOR, WIDTH, project

    assert project(0, 0) == (WIDTH / 2, EQUATOR)
    west, north = project(-90, 45)
    east, south = project(90, -45)
    assert (west, east) == (WIDTH / 4, WIDTH * 3 / 4)
    assert EQUATOR - north == pytest.approx(south - EQUATOR, abs=0.2) and north < EQUATOR


def _steps(reported: list) -> list:
    return list(dict.fromkeys(state["meta"]["step"] for state in reported))


def test_only_a_load_that_asks_wikidata_has_a_step_for_it(load, wikidata, settings):
    from app_explorer.tasks import discogs_etl

    without = load(11, 13)
    assert "wikidata" not in _steps(without)
    assert not any(state["meta"]["with_wikidata"] for state in without)
    assert discogs_etl.run()["with_wikidata"] is False

    settings(places="wikidata")
    asked = load(11, 13)
    assert _steps(asked)[-2:] == ["connections", "wikidata"]
    # From the start, so that the page shows it before it begins
    assert all(state["meta"]["with_wikidata"] for state in asked)
    # Also when there is nothing left to ask
    assert _steps(load(11, 13))[-1] == "wikidata"
    assert discogs_etl.run()["with_wikidata"] is True


def test_a_load_that_goes_on_has_the_steps_it_will_do(load, wikidata, settings):
    class Stopped(BaseException):
        """What ends a load halfway."""

    def stop(url):
        if "/releases/13" in url:
            raise Stopped

    # Turned on after the load was stopped
    with pytest.raises(Stopped):
        load(11, 13, before=stop)
    settings(places="wikidata")
    went_on = load(11, 13)

    assert all(state["meta"]["continued"] and state["meta"]["with_wikidata"] for state in went_on)
    assert _steps(went_on)[-1] == "wikidata"
    assert wikidata.asked


def test_the_percentage_goes_on_while_wikidata_is_asked(load, wikidata, turned_on, monkeypatch):
    monkeypatch.setattr("app_explorer.discogs_extractor.extractor_places.ETLPlaces.AT_ONCE", 1)

    told = [state["meta"] for state in load(11, 13, 14)]

    shares = [state["share"] for state in told]
    assert shares == sorted(shares)
    questions = [state for state in told if state["step"] == "wikidata" and state["artists"]]
    assert [(state["artist"], state["artists"]) for state in questions] == [(number, 4) for number in range(1, 5)]
    assert {state["now"] for state in questions} == {"where your artists come from"}
    assert questions[0]["share"] < questions[-1]["share"] < 1


def test_a_load_that_fails_says_whether_it_asks_wikidata(load, turned_on, app_dir):
    from utils import ManageDB

    def fail(url):
        if "/releases/13" in url:
            raise ZeroDivisionError

    with pytest.raises(ZeroDivisionError):
        load(11, 13, before=fail)

    assert ManageDB(str(app_dir / "collection.db")).failure()["with_wikidata"] is True
