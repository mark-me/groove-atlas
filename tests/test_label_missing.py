"""Tests for what a label released that is not in the collection: the choice, the question, and the page."""

import re

import fake_discogs
import pytest
import requests
import yaml

STUDIO, LIVE = "Q208569", "Q209939"
HEADERS = {"X-Groove-Atlas": "1"}
LABEL = 70


class Answer:
    """What `requests` gives back."""

    def __init__(self, rows: list) -> None:
        self.rows = [{name: {"value": str(value)} for name, value in row.items()} for row in rows]

    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict:
        return {"results": {"bindings": self.rows}}


def album(master, title: str, by: tuple = ("New One", 900), articles: int = 1, year: int | None = 1960, kind: str = STUDIO) -> list:
    """What Wikidata says of one album: a row for its kind, its date and who it is by."""
    about = {"master": master, "work": f"http://www.wikidata.org/entity/Q{articles}{title}", "workLabel": title, "articles": articles}
    rows = [about | {"kind": f"http://www.wikidata.org/entity/{kind}"}]
    if year:
        rows += [about | {"date": f"{year + 1}-01-01T00:00:00Z"}, about | {"date": f"{year}-05-01T00:00:00Z"}]
    if by:
        name, number = by
        who = {"by": f"http://www.wikidata.org/entity/{name}", "byLabel": name}
        rows.append(about | who | ({"number": number} if number else {}))
    return rows


@pytest.fixture
def wikidata(app_dir, monkeypatch):
    """Says of each label what is in `known`, and keeps which labels it was asked for."""
    from app_explorer.discogs_extractor import extractor_wikidata

    class Wikidata:
        known = {}
        is_silent = False
        asked = []

    made_up = Wikidata()
    made_up.known, made_up.asked = {}, []

    def post(address, data=None, **sent):
        if address != extractor_wikidata.ADDRESS or "P1955" not in data["query"]:
            return Answer([])
        (number,) = re.findall(r'"(\d+)"', data["query"].partition("}")[0])
        made_up.asked.append(int(number))
        if made_up.is_silent:
            raise requests.ConnectionError("no way there")
        return Answer([{"discogs": number} | row for some in made_up.known.get(int(number), []) for row in some])

    monkeypatch.setattr(extractor_wikidata.requests, "post", post)
    monkeypatch.setattr(extractor_wikidata.time, "sleep", lambda seconds: None)
    return made_up


@pytest.fixture
def file(app_dir):
    """The file with the labels that are turned on."""
    path = app_dir / "labels.yml"
    path.unlink(missing_ok=True)
    yield path
    path.unlink(missing_ok=True)


@pytest.fixture
def shelf(load, wikidata, file, settings, monkeypatch):
    """Loads a collection with record 12 by Other Band and 14 by Solo on the label, with Wikidata on."""
    settings(places="wikidata")
    monkeypatch.setattr(fake_discogs, "LABELS", {id_: [(LABEL, "Blue Tone", f"BT {id_}")] for id_ in (12, 14)})
    return lambda **options: load(12, 14, **options)


@pytest.fixture
def choose(client):
    """Turns a label on or off with the button on its page."""
    return lambda what="show", id_label=LABEL: client.post(f"/label/{id_label}", data={"missing": what}, headers=HEADERS)


def part(page: str) -> str:
    return re.search(r'<section id="missing".*?</section>', page, re.S)[0]


def titles(page: str, row: str) -> list:
    """The titles in one of the two rows."""
    head = {"new": "By artists you do not have yet", "have": "By artists you have"}[row]
    listed = part(page).partition(f"<h3>{head}</h3>")[2].partition("<h3>")[0]
    return re.findall(r"<a [^>]+><img [^>]+>(?:<span[^>]*>\d+</span>)? ?([^<]+)</a>", listed)


def test_the_button_turns_it_on_and_off_and_a_load_keeps_that(shelf, client, choose, file, wikidata):
    wikidata.known = {LABEL: [album(500, "Missed")]}
    shelf()
    assert "Show what I miss" in client.get("/label/70").text and wikidata.asked == []

    page = choose().text
    assert "The next load asks Wikidata what Blue Tone released" in page and "Stop showing" in page
    assert yaml.safe_load(file.read_text()) == [{"id": 70, "name": "Blue Tone"}]
    before = file.read_text()

    shelf()
    assert file.read_text() == before
    assert titles(client.get("/label/70").text, "new") == ["Missed"]

    assert "Show what I miss" in choose("stop").text
    assert titles(client.get("/label/70").text, "new") == []


def test_the_next_load_removes_what_was_turned_off(shelf, choose, wikidata, query):
    wikidata.known = {LABEL: [album(500, "Missed")]}
    shelf()
    choose()
    shelf()
    assert query("SELECT id_label, id_master FROM label_album") == [(70, 500)]

    choose("stop")
    shelf()

    assert query("SELECT * FROM label_album") == []
    assert wikidata.asked == [70]


def test_the_rows_are_by_who_you_have_and_the_best_known_come_first(shelf, client, choose, wikidata):
    wikidata.known = {LABEL: [
        album(500, "Little known"),
        album(501, "Well known", articles=9),
        album(502, "By Solo", by=("Solo at Wikidata", 5)),
        # Ann O'Neil has no record of her own here
        album(503, "By a guest", by=("Ann", 3), articles=5),
        album(504, "Live", kind=LIVE),
        album(505, "By nobody known", by=None, articles=0),
        album(506, "Later", articles=1, year=1970),
        album("1001-text", "No number"),
        # You have these by another pressing, whichever label that is on
        album(112, "Second"), album(114, "Fourth", by=("Solo", 5)),
    ]}  # fmt: skip
    choose_first(shelf, choose)

    page = client.get("/label/70").text

    assert titles(page, "new") == ["Well known", "By a guest", "Little known", "Later", "By nobody known"]
    assert titles(page, "have") == ["By Solo"]
    # The name as Discogs has it, and a link only to who has a page
    assert '<a href="/artist/5">Solo</a>' in part(page)
    assert "New One" in part(page) and "/artist/900" not in page and "/artist/3" not in part(page)
    assert ">1960</span> Little known" in page


def choose_first(shelf, choose) -> None:
    """A label can only be turned on when its page is there, so after a load."""
    shelf()
    choose()
    shelf()


def test_not_for_me_takes_it_out(shelf, client, choose, wikidata, app_dir):
    wikidata.known = {LABEL: [album(500, "Missed"), album(501, "Other")]}
    choose_first(shelf, choose)
    (app_dir / "hidden.yml").unlink(missing_ok=True)

    assert client.post("/album/master/500/hide", headers=HEADERS).status_code == 200
    assert titles(client.get("/label/70").text, "new") == ["Other"]
    assert yaml.safe_load((app_dir / "hidden.yml").read_text()) == [{"type": "master", "id": 500, "title": "Missed", "by": "New One"}]

    client.post("/album/master/501/hide", headers=HEADERS)
    assert "There is nothing that you miss" in client.get("/label/70").text


def test_an_album_by_someone_new_has_a_page_and_a_cover_from_the_same_load(shelf, client, choose, wikidata):
    wikidata.known = {LABEL: [album(500, "Missed")]}
    choose_first(shelf, choose)

    listed = part(client.get("/label/70").text)
    assert 'href="/album/master/500"' in listed and 'src="primary-500.jpg"' in listed

    answer = client.get("/album/master/500")
    assert answer.status_code == 200
    assert "<h1>Missed</h1>" in answer.text and "New One" in answer.text and "/artist/900" not in answer.text


def test_the_details_of_a_label_come_first_and_leave_room_for_your_artists(shelf, choose, wikidata, query, monkeypatch):
    from app_explorer.discogs_extractor import extractor_album

    monkeypatch.setattr(extractor_album, "FOR_LABELS", 2)
    monkeypatch.setattr(extractor_album, "ALBUMS_PER_LOAD", 3)
    wikidata.known = {LABEL: [album(500 + number, f"Album {number}", articles=9 - number) for number in range(5)]}
    # So nothing is fetched yet for the artists
    with monkeypatch.context() as patch:
        patch.setattr(extractor_album, "ALBUMS_PER_LOAD", 0)
        shelf()
    choose()
    shelf()

    # And of the artists what most people have
    assert query("SELECT id_album FROM album ORDER BY id_album") == [(202,), (500,), (501,)]


def test_half_of_the_most_is_by_new_artists(shelf, choose, wikidata, app_dir):
    from app_explorer.missing import missing_of_label
    from db_operations import DBStorage

    wikidata.known = {LABEL: [album(500 + n, f"New {n}") for n in range(8)] + [album(600 + n, f"Solo {n}", by=("Solo", 5), articles=5) for n in range(6)]}
    choose_first(shelf, choose)
    db = DBStorage(str(app_dir / "collection.db"))

    sizes = {qty: [len(missing_of_label(db, LABEL, qty)[row]) for row in ("new", "have")] for qty in (4, 10, 12, 13, 50)}

    assert sizes == {4: [2, 2], 10: [5, 5], 12: [6, 6], 13: [7, 6], 50: [8, 6]}


def test_after_twelve_the_others_are_behind_a_line(shelf, client, choose, wikidata):
    wikidata.known = {LABEL: [album(500 + number, f"Album {number}") for number in range(15)]}
    choose_first(shelf, choose)

    page = client.get("/label/70").text

    assert len(titles(page, "new")) == 15
    assert len(titles(page.partition('<details id="missing-new">')[0] + "</section>", "new")) == 12
    assert "Show 3 more" in page


def test_a_label_that_wikidata_does_not_have_says_so_and_is_not_asked_again(shelf, client, choose, wikidata):
    choose_first(shelf, choose)
    shelf()

    assert "Wikidata has no studio albums of this label" in client.get("/label/70").text
    assert wikidata.asked == [70]


def test_with_wikidata_off_nothing_is_asked_and_the_page_leads_to_the_switch(shelf, client, choose, wikidata, settings, query):
    wikidata.known = {LABEL: [album(500, "Missed")]}
    choose_first(shelf, choose)
    settings(places=None)

    page = part(client.get("/label/70").text)
    assert 'href="/config/loading#places"' in page and "Missed" not in page and "label-choice" not in page

    shelf()
    assert query("SELECT * FROM label_album") == []
    assert wikidata.asked == [70]


def test_a_load_goes_on_when_wikidata_is_silent_and_keeps_what_there_was(shelf, client, choose, wikidata, app_dir, monkeypatch):
    from app_explorer.tasks import discogs_etl
    from db_operations import DBStorage

    wikidata.known = {LABEL: [album(500, "Missed")]}
    choose_first(shelf, choose)
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("UPDATE label_album SET dt_asked = dt_asked - INTERVAL 200 DAY")
    db.execute_sql("CHECKPOINT")
    results, run = [], discogs_etl.run
    monkeypatch.setattr(discogs_etl, "run", lambda: results.append(run()))
    wikidata.is_silent = True

    shelf()

    assert results[0]["wikidata_missing"] is True and results[0]["records"] == 2
    assert titles(client.get("/label/70").text, "new") == ["Missed"]


@pytest.mark.parametrize("content", ["- {id: 70", "id: 70", "- {id: seventy}", "- {name: Blue Tone}", "- {id: -1}"])
def test_a_file_that_cannot_be_used_stays_as_it_is(shelf, client, choose, wikidata, file, query, content):
    wikidata.known = {LABEL: [album(500, "Missed")]}
    choose_first(shelf, choose)
    file.write_text(content)

    assert "The file labels.yml cannot be used" in client.get("/label/70").text
    assert "nothing has changed" in choose().text
    shelf()

    assert file.read_text() == content
    assert query("SELECT id_master FROM label_album") == [(500,)]


def test_only_the_app_itself_can_turn_it_on_and_only_a_label_you_have(shelf, client, choose, file):
    shelf()

    assert client.post("/label/70", data={"missing": "show"}).status_code == 403
    assert choose(id_label=71).status_code == 404
    assert not file.exists()


def test_a_title_cannot_put_html_in_the_page(shelf, client, choose, wikidata):
    wikidata.known = {LABEL: [album(500, "<i>x</i>", by=("<i>y</i>", None))]}
    choose_first(shelf, choose)

    for address in ("/label/70", "/album/master/500"):
        page = client.get(address).text
        assert "&lt;i&gt;x" in page and "<i>x</i>" not in page and "<i>y</i>" not in page


def test_of_two_works_with_one_number_the_best_known_name_counts(app_dir):
    from app_explorer.discogs_extractor.extractor_label import albums_of

    rows = album(7, "Old", articles=8, year=1960) + album(7, "New edition", articles=2, year=1990) + album(8, "Q123")
    # A date and an artist that are not known
    rows += [rows[0] | {"date": "http://www.wikidata.org/.well-known/genid/1"}, rows[0] | {"by": "http://www.wikidata.org/.well-known/genid/2", "byLabel": "t2"}]

    rows = [{name: str(value) for name, value in row.items()} for row in rows]

    assert albums_of(rows) == [{"id_master": 7, "title": "Old", "year": 1960, "qty_articles": 8, "id_artist": 900, "name_artist": "New One"}]
