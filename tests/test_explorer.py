"""Tests for the explorer as a place in the app: where its doors are, what is at a star, and the logbook."""

import re

import fake_discogs
import pytest
import yaml

ASK = {"X-Groove-Atlas": "1"}
# Where the door on the page of Solo leads to
START = "/explore/master/114?kind=start"


@pytest.fixture
def universe(load, monkeypatch):
    """Solo (5) has release 14, and is on an album by each of these."""
    rows = [fake_discogs._by_solo(300 + n, f"Album {n}", role="Appearance", artist=f"Dark {n}", has=10 + n) for n in range(8)]
    rows += [fake_discogs._by_solo(400 + n, f"Second {n}", role="Appearance", artist="Dark 0", has=5) for n in range(2)]
    monkeypatch.setattr(fake_discogs, "LISTS", {5: rows})
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", rows)
    load(14)


@pytest.fixture
def log(app_dir):
    """The stops in the file."""
    return lambda: yaml.safe_load((app_dir / "journey.yml").read_text()) or []


@pytest.fixture
def fly(client):
    """Goes to an address as the script does, and gives the part of the page."""

    def go(address: str) -> str:
        answer = client.post(address, headers=ASK, follow_redirects=True)
        assert answer.status_code == 200 and "<html" not in answer.text
        return answer.text

    return go


def ways(page: str) -> list:
    return [address.replace("&amp;", "&") for address in re.findall(r'class="way [^"]*" href="([^"]*)"', page)]


def star(page: str) -> str:
    return re.search(r'<h1 id="star"[^>]*>(.*?)</h1>', page)[1]


def test_someone_can_travel_by_the_links_alone(universe, client, app_dir):
    page = client.get("/explore/artist/5", follow_redirects=True).text

    assert star(page) == "Solo" and "<html" in page and "You have it" in page
    there = client.get(ways(page)[0]).text
    assert star(there).startswith("Dark") and "You do not have it" in there
    assert "Solo is in the credits of a record by Dark" in there and re.search(r"From <cite>.*?</cite> to <cite>Album \d</cite>", there)
    # Only the script keeps a logbook, as a link changes nothing
    assert not (app_dir / "journey.yml").exists()


def test_each_way_that_is_chosen_is_a_stop(universe, client, fly, log):
    page = fly(START)
    page = fly(ways(page)[0])
    name = star(page)

    first, second = log()
    assert (first["name"], first["kind"]) == ("Solo", "start") and "tie" not in first
    assert second["name"] == name and second["kind"] in ("person", "signal")
    assert second["tie"] == {"kind": "person", "who": "Solo", "did": ["made", "credit"], "by": ["Solo", name]}
    assert second["at"] == {"type": "master", "id": 114, "title": "Fourth"}
    # The place by itself knows from the logbook how you came, and the door of the explorer leads there
    again = client.get("/explore/", follow_redirects=True).text
    assert star(again) == name and "Solo is in the credits of" in again and "You are here" in again
    assert f"You are at {name}" in client.get("/").text


def test_another_album_of_the_star_is_no_new_stop_and_leaves_why_you_came(universe, client, fly, log):
    fly(START)
    fly("/explore/master/300?kind=person&person=5&at=master-114")
    page = fly("/explore/master/400?kind=chosen")

    assert [stop["id"] for stop in log()] == [114, 400]
    assert log()[1]["to"] == {"type": "master", "id": 300, "title": "Album 0"}
    # The tie is about the album of before
    assert "to <cite>Album 0</cite>" in page and "<h2>Second 0</h2>" in page


def test_the_titles_say_when_someone_is_on_another_album_of_the_artist(universe, fly):
    fly("/explore/master/400?kind=start")
    page = fly("/explore/master/114?kind=person&person=5&at=master-300")

    assert "From <cite>Album 0</cite>, also by Dark 0, to <cite>" in page


def test_what_someone_makes_up_in_the_address_is_not_kept(universe, fly, log):
    fly("/explore/master/300?kind=person&person=99&at=master-114")
    fly("/explore/master/301?kind=nonsense&at=x-y")

    assert [(stop["kind"], "tie" in stop) for stop in log()] == [("chosen", False), ("chosen", False)]


@pytest.mark.parametrize("address", ["/explore/master/999", "/explore/star/1", "/explore/artist/999", "/explore/record/999", "/explore/other/300"])
def test_what_is_no_star_is_not_found(universe, client, address):
    assert client.get(address).status_code == 404


def test_the_rest_of_an_address_goes_no_further(universe, client):
    answer = client.get("/explore/artist/5?type_album=release&_external=1&kind=back")

    assert answer.headers["Location"] == "/explore/master/114?kind=start"


def test_a_signal_does_not_say_who_it_is(universe, client):
    page = client.get("/explore/artist/5", follow_redirects=True).text

    signal = re.search(r'<a class="way is-signal" href="([^"]*)">(.*?)</a>', page, re.S)
    assert "An unknown signal" in signal[2] and "Dark" not in signal[2] and "Album" not in signal[2]


def test_the_panel_marks_the_ways_to_who_you_have(universe, client, monkeypatch):
    def marked() -> list:
        page = client.get("/explore/master/301").text
        return [("is-yours" in kind, "You have this one" in text, "An unknown signal" in text) for kind, text in re.findall(r'<a class="(way [^"]*)"[^>]*>(.*?)</a>', page, re.S)]

    shown = marked()
    assert (True, True, False) in shown and all(edge == says for edge, says, _ in shown)
    # Nor does it say so of a signal, when that is one of yours
    from app_explorer.analytics.ways import Ways

    found = Ways.from_album
    monkeypatch.setattr(Ways, "from_album", lambda *asked: [way | {"is_yours": True} for way in found(*asked)])
    signals = [one for one in marked() if one[2]]
    assert signals and not any(edge or says for edge, says, _ in signals)


def _names(page: str) -> list:
    return re.findall(r'<a class="way [^"]*"[^>]*>\s*<b>(.*?)</b>', page)


def test_the_choice_of_ways_stays_in_this_browser(universe, client, log, app_dir):
    page = client.get("/explore/master/301?only=mine")
    cookie = client.get_cookie("explorer-only", path="/explore")

    assert _names(page.text) == ["Solo"] and 'is-on" aria-current="true" data-only href="/explore/master/301?only=mine"' in page.text
    assert cookie.value == "mine" and cookie.max_age > 300 * 24 * 3600 and cookie.http_only
    # Also at another place, and when other ways are asked for
    for address in ("/explore/master/302", "/explore/master/301?again=1"):
        assert _names(client.get(address, headers=ASK).text) == ["Solo"]
    # It is no stop
    assert not (app_dir / "journey.yml").exists()
    assert len(_names(client.get("/explore/master/301?only=all").text)) > 1 and len(_names(client.get("/explore/master/301").text)) > 1


def test_a_song_that_others_have_too_is_a_way_to_them(records, client, fly, log):
    # The made-up records have the titles of their tracks in common
    records((21, [1], ["Rock"], []), (22, [5], ["Rock"], []))
    # Also when you only want to see who you do not have
    page = fly("/explore/master/121?kind=start&only=new")

    songs = re.search(r'<details class="explorer-songs".*?</details>', page, re.S)[0]
    assert " open" not in songs.split(">")[0] and "Songs here that others have too" in songs
    address, name = re.search(r'href="([^"]*kind=song[^"]*)">(.*?)</a>', songs).groups()
    there = fly(address.replace("&amp;", "&"))

    assert name == star(there) == "Solo"
    assert re.search(r'class="explorer-why">The Duo and Solo both (recorded the song|have a track called) “', there)
    assert log()[-1]["kind"] == "song" and log()[-1]["tie"]["by"] == ["The Duo", "Solo"]


def test_without_a_song_of_others_there_is_no_line_for_them(universe, client, fly):
    yours = fly(START)
    other = fly(ways(yours)[0])

    assert "You do not have it" in other
    assert "explorer-songs" not in yours + other


def test_what_is_no_choice_is_all_ways(universe, client):
    client.set_cookie("explorer-only", "nonsense", path="/explore")

    for address in ("/explore/master/301", "/explore/master/301?only=<b>"):
        page = client.get(address).text
        assert len(_names(page)) > 1 and 'is-on" aria-current="true" data-only href="/explore/master/301?only=all"' in page
    assert client.get_cookie("explorer-only", path="/explore").value == "all"


def test_without_a_way_of_that_kind_it_says_how_to_go_on(universe, client):
    page = client.get("/explore/master/114?only=mine").text

    assert not _names(page) and "Nobody here leads to another artist you have. <b>All ways</b> has the others." in page
    # The choice is still there
    assert page.count("data-only") == 3


def test_when_nothing_leads_on_another_choice_is_no_way_out(universe, client, monkeypatch):
    from app_explorer.analytics.ways import Ways

    monkeypatch.setattr(Ways, "from_album", lambda *_: [])

    assert "Nothing leads on from here." in client.get("/explore/master/114?only=new").text


@pytest.mark.parametrize("only", ["all", "new", "mine"])
def test_the_step_of_a_course_is_there_with_each_choice(universe, client, query, only):
    [(goal,)] = query("SELECT id_star FROM star WHERE name = 'Dark 3'")
    client.post("/explore/course", data={"star": goal}, headers=ASK)

    page = client.get(f"/explore/master/114?only={only}").text

    assert _names(page)[0] == "Dark 3" and "On your course" in page
    assert len(_names(page)) == (1 if only == "mine" else 5)


def test_other_ways_are_no_stop(universe, client, fly, log):
    fly(START)
    page = client.get("/explore/master/114?again=1", headers=ASK).text

    assert "again=2" in page and len(log()) == 1


def test_where_you_were_lately_is_no_way(universe, fly):
    page = fly(START)
    at = re.search(r"/explore/(\w+/\d+)", ways(page)[0])[1]
    fly(ways(page)[0])
    page = fly(START)

    assert ways(page) and not any(at in way for way in ways(page))


def test_the_doors_are_there_only_when_there_is_a_journey(universe, client, query):
    galaxy = client.get("/galaxies?album=14").text
    found = client.get("/search?q=solo").text

    for page in (client.get("/artist/5").text, found):
        assert "/explore/artist/5" in page
    for page in (client.get("/collection_item/14").text, galaxy):
        assert "/explore/record/14" in page


def test_an_artist_without_a_way_has_no_door(load, client, monkeypatch):
    monkeypatch.setattr(fake_discogs, "LISTS", {5: [fake_discogs._by_solo(114, "Fourth")]})
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", [fake_discogs._by_solo(114, "Fourth")])
    load(14)

    for address in ("/artist/5", "/collection_item/14", "/galaxies?album=14", "/search?q=solo"):
        assert "Fly from here" not in client.get(address).text
    assert client.get("/explore/artist/5").status_code == 404
    assert "nowhere to fly to yet" in client.get("/explore/").text


def test_before_the_first_load_with_stars_it_says_so(universe, client, app_dir):
    from db_operations import DBStorage

    db = DBStorage(str(app_dir / "collection.db"))
    for table in ("star", "star_album", "star_person", "star_tie"):
        db.execute_sql(f"DROP TABLE {table}")

    page = client.get("/explore/").text
    assert "The next load puts them in their place" in page and '<h1 class="explorer-title">Galactic Groove</h1>' in page
    assert "<title>Groove Atlas - Galactic Groove</title>" in page
    assert client.get("/explore/master/114").status_code == 404
    assert "Fly from here" not in client.get("/artist/5").text + client.get("/collection_item/14").text


def test_you_choose_where_to_begin(universe, client):
    page = client.get("/explore/").text
    found = client.get("/explore/?begin=1&q=dark+3", headers=ASK).text

    assert "Where do you leave from?" in page and "<b>Solo</b>" in page
    assert "<html" not in found and re.findall(r"<b>(.*?)</b>", found) == ["Dark 3"]
    assert "No star is called “zzz”" in client.get("/explore/?q=zzz").text
    # What is no word at all finds nothing, and the text is only text
    assert "No star is called “%&lt;”" in client.get("/explore/?q=%25<").text


def test_the_logbook_is_there_after_a_load_and_begins_anew_when_you_ask(universe, client, fly, log, load):
    fly(START)
    fly("/explore/master/300?kind=person&person=5&at=master-114")
    before = log()
    load(14)

    assert log() == before
    assert star(client.get("/explore/", follow_redirects=True).text) == "Dark 0"
    client.post("/album/master/300/look_for", headers=ASK)
    assert "on your list" in client.get("/explore/master/300").text
    assert client.post("/explore/begin").status_code == 403
    assert client.post("/explore/begin", headers=ASK).json == {"success": True}
    assert log() == [] and "Dark 0" in client.get("/in_the_shop").text


def test_a_stop_that_is_no_star_any_more_cannot_be_chosen(universe, client, fly, app_dir):
    fly(START)
    stops = yaml.safe_load((app_dir / "journey.yml").read_text())
    gone = {"star": 7, "type": "master", "id": 7, "name": "Gone", "title": "Lost", "tie": {"kind": "person"}, "near": "x"}
    (app_dir / "journey.yml").write_text(yaml.safe_dump([gone, *stops]))

    page = client.get("/explore/master/114").text
    assert "<b>Gone</b> <small>No longer a star</small>" in page and "You chose this one yourself" in page
    # Ending there, the journey begins anew instead of with an error
    (app_dir / "journey.yml").write_text(yaml.safe_dump([gone]))
    assert "Where do you leave from?" in client.get("/explore/").text


@pytest.mark.parametrize("text", ["{not yaml", "a: 1", "- {star: x, type: master, id: 1}"])
def test_a_file_that_cannot_be_used_stays_as_it_is(universe, client, app_dir, text):
    file = app_dir / "journey.yml"
    file.write_text(text)

    page = client.post("/explore/master/300?kind=start", headers=ASK)

    assert page.status_code == 200 and "cannot be used" in page.text and star(page.text) == "Dark 0"
    assert client.post("/explore/begin", headers=ASK).status_code == 409
    assert client.get("/").status_code == 200 and "cannot be used" in client.get("/explore/").text
    assert file.read_text() == text


def test_the_logbook_shows_fifty_stops_and_all_when_asked(universe, client, app_dir):
    stop = {"type": "master", "id": 300, "name": "Dark", "title": "Album"}
    (app_dir / "journey.yml").write_text(yaml.safe_dump([stop | {"star": n} for n in range(60)]))

    page, whole = client.get("/explore/master/114").text, client.get("/explore/master/114?log=1").text

    assert re.findall(r'<li[^>]* value="(\d+)"', page)[::49] == ["60", "11"] and "All 60 stops" in page
    assert len(re.findall(r'<li[^>]* value="\d+"', whole)) == 60 and "All 60 stops" not in whole


def test_an_album_by_someone_else_says_whose_it_is_on_the_list(universe, client, app_dir):
    client.post("/album/master/300/look_for", headers=ASK)

    assert yaml.safe_load((app_dir / "shopping.yml").read_text())[0]["by"] == "Dark 0"


def test_it_fills_the_screen_with_one_way_back(universe, client):
    page = client.get("/explore/master/114").text

    assert "site-header" not in page and "foot-link" not in page and 'id="leave" href="/home"' in page


def _tabs(page: str) -> list:
    return re.findall(r'<a href="([^"]*)"[^>]*>([^<]*)</a>', page.partition('<nav class="part-tabs"')[2].partition("</nav>")[0])


def test_the_explorer_is_the_last_tab_of_home(universe, client, app_dir):
    for address in ("/", "/galaxies"):
        assert _tabs(client.get(address).text) == [("/home", "Home"), ("/galaxies", "Galaxies"), ("/explore/", "Explorer")]
    page = client.get("/explore/").text

    # It still fills the screen, without the menu and the tabs
    assert "Where do you leave from?" in page and "part-tabs" not in page and "navbar" not in page
    assert not (app_dir / "journey.yml").exists()


def test_the_tab_goes_on_where_you_are_and_is_no_stop(universe, client, fly, log):
    fly("/explore/master/301?kind=start")
    before = log()

    answer = client.get("/explore/", follow_redirects=True)

    assert answer.request.path == "/explore/master/301" and log() == before


def test_the_explorer_has_a_name_and_the_app_keeps_its_own(universe, client, app_dir):
    begin = client.get("/explore/").text
    there = client.get(START).text

    assert re.search(r'<h1 class="explorer-title">Galactic Groove</h1>\s*<h2 id="begin">Where do you leave from\?</h2>', begin)
    assert "<title>Groove Atlas - Galactic Groove</title>" in begin and "<title>Groove Atlas - Solo - Galactic Groove</title>" in there
    # In the bar it is no heading, and not where it is large already
    assert '<span class="explorer-name">Galactic Groove</span>' in there and "explorer-name" not in begin
    for page in (begin, there):
        assert re.search(r'id="leave" href="/home">.*</i> Groove Atlas</a>', page) and page.count("<h1") == 1
    # After a flight the script says it
    script = client.get("/static/explorer.js").text
    assert "document.title = `Groove Atlas - ${name} - Galactic Groove`" in script
    assert ">Explorer</a>" in client.get("/").text


def test_without_stars_there_is_no_tab(universe, client, query, app_dir):
    from db_operations import DBStorage

    DBStorage(str(app_dir / "collection.db")).execute_sql("DROP TABLE star")

    assert _tabs(client.get("/").text) == [("/home", "Home"), ("/galaxies", "Galaxies")]


def test_when_nobody_leads_to_another_artist_there_is_no_tab(load, client, monkeypatch):
    monkeypatch.setattr(fake_discogs, "LISTS", {5: [fake_discogs._by_solo(114, "Fourth")]})
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", [fake_discogs._by_solo(114, "Fourth")])
    load(14)

    assert ("/explore/", "Explorer") not in _tabs(client.get("/").text)
