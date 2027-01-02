"""Tests for the road travelled: a journey or a set as a line through the stars, with its list, and the view it is seen in."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.usefixtures("apart")
STATIC = Path(__file__).parents[1] / "src/app_explorer/static"
ASK = {"X-Groove-Atlas": "1"}
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(not NODE, reason="Node is not installed")
START = """
    import { pathToFileURL } from 'node:url';
    const load = name => import(pathToFileURL(`${process.argv[1]}/${name}`));
    const say = what => console.log(JSON.stringify(what));
    const { legsOf, starsOf, strengthOf, viewOf } = await load('road_view.js');
    const { Ship, matrixOf, projected } = await load('ship.js');
"""


@pytest.fixture
def node(tmp_path):
    """Runs a script with the modules, and gives what it says."""
    (tmp_path / "package.json").write_text('{"type": "module"}')
    for name in ("ship.js", "road_view.js"):
        (tmp_path / name).write_text((STATIC / name).read_text())

    def run(script: str):
        done = subprocess.run([NODE, "--input-type=module", "-e", START + script, str(tmp_path)], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout)

    return run


@pytest.fixture
def trio(records, query):
    """Player 21 and 23 with 22 between them, and 26 whom nobody knows. Gives the album of each."""
    records((31, [21], ["Rock"], [22]), (32, [23], ["Rock"], [22]), (34, [26], ["Rock"], []))
    return {name: (type_album, id_album) for name, type_album, id_album in query("SELECT s.name, a.type, a.id_album FROM star s JOIN star_album a USING (id_star)")}


@pytest.fixture
def visit(client, trio):
    def go(name: str, **how) -> None:
        type_album, id_album = trio[name]
        assert client.post(f"/explore/{type_album}/{id_album}", query_string=how, headers=ASK).status_code == 200

    return go


def road(client, **which) -> tuple[str, dict]:
    answer = client.get("/explore/road", query_string=which, headers=ASK)
    assert answer.status_code == 200
    return answer.text, json.loads(re.search(r'id="road-stops">(.*?)</script>', answer.text, re.DOTALL)[1])


def test_the_road_has_every_stop_with_what_leads_to_it(client, trio, visit, app_dir):
    visit("Player 21", kind="start")
    visit("Player 23", kind="person", person=22, at="{}-{}".format(*trio["Player 21"]))
    visit("Player 26", kind="chosen")
    visit("Player 21", kind="back")
    before = (app_dir / "journey.yml").read_bytes()

    page, found = road(client)

    assert [(stop["name"], stop["line"]) for stop in found["stops"]] == [("Player 21", None), ("Player 23", "way"), ("Player 26", "jump"), ("Player 21", "jump")]
    assert found["stops"][0]["place"] == found["stops"][3]["place"]
    assert not found["isSet"]
    assert "3 stars in 3 flights" in page
    # The last stop is first in the list
    assert re.findall(r'data-stop="(\d)"', page) == ["3", "2", "1", "0"]
    # Looking at it changes nothing
    assert (app_dir / "journey.yml").read_bytes() == before


def test_where_you_began_anew_there_is_no_line(client, visit):
    visit("Player 21", kind="start")
    visit("Player 26", kind="start")
    assert [stop["line"] for stop in road(client)[1]["stops"]] == [None, None]


def test_a_star_that_is_gone_stays_in_the_list_without_a_line(client, visit, app_dir):
    visit("Player 21", kind="start")
    visit("Player 26", kind="chosen")
    visit("Player 23", kind="chosen")
    file = app_dir / "journey.yml"
    kept = yaml.safe_load(file.read_text())
    stops = kept["stops"] if isinstance(kept, dict) else kept
    stops[1]["star"] = 987654
    stops[1]["id"] = 987654
    file.write_text(yaml.safe_dump(kept))

    page, found = road(client)

    assert [(stop["place"] is None, stop["line"]) for stop in found["stops"]] == [(False, None), (True, None), (False, None)]
    assert "No longer a star" in page


def test_a_set_is_a_line_along_its_artists(client, trio, app_dir):
    def track(name: str, title: str, key: int) -> dict:
        type_album, id_album = trio[name]
        return {"key": key, "type": type_album, "id": id_album, "title": title}

    from app_explorer.sets import load_sets

    tracks = [track("Player 21", "One", 1), track("Player 21", "Two", 2), track("Player 26", "Three", 3)]
    (app_dir / "sets.yml").write_text(yaml.safe_dump([{"id": 1, "name": "Late night", "tracks": tracks}, {"id": 2, "name": "Empty", "tracks": []}]))
    assert load_sets(str(app_dir / "collection.db"))

    page, found = road(client, set=1)

    assert found["isSet"]
    # Two tracks at one star have no line between them
    assert [(stop["title"], stop["line"]) for stop in found["stops"]] == [("One", None), ("Two", None), ("Three", "jump")]
    assert re.findall(r'data-stop="(\d)"', page) == ["0", "1", "2"]
    assert "Late night" in page and "Empty" not in page
    # A set that is not there is the journey
    assert not road(client, set=77)[1]["isSet"]


def test_the_button_is_there_from_the_second_star_on(client, trio, visit):
    address = "/explore/{}/{}".format(*trio["Player 21"])
    visit("Player 21", kind="start")
    assert " data-road" not in client.get(address).text
    visit("Player 21", kind="chosen")
    assert " data-road" not in client.get(address).text
    visit("Player 26", kind="chosen")
    assert " data-road" in client.get(address).text


@needs_node
@pytest.mark.parametrize(("width", "height", "room"), [(1280, 800, [0, 70, 840, 800]), (360, 740, [0, 200, 360, 444]), (740, 360, [0, 0, 444, 360])], ids=["wide", "phone", "phone on its side"])
@pytest.mark.parametrize("qty", [2, 16, 300])
def test_the_whole_road_is_in_view(node, width, height, room, qty):
    outside = node(f"""
        let seed = 7;
        const any = () => (seed = seed * 16807 % 2147483647) / 2147483647 - .5;
        const places = Array.from({{ length: {qty} }}, () => [any() * 700, any() * 180, any() * 700]);
        const [width, height, [left, top, right, bottom]] = [{width}, {height}, {room}];
        const half = Math.tan(.5) * .82 / height;
        const ship = new Ship();
        ship.hangAt(places[0]);
        ship.glideTo(viewOf(places, ship.yaw, half * (right - left), half * (bottom - top)), 2200);
        for (let n = 0; n < 200; n++) ship.step(16);
        const matrix = matrixOf(ship, width, height, [(left + right) / width - 1, 1 - (top + bottom) / height]);
        say(places.map(place => projected(matrix, place, width, height)).filter(([x, y, deep]) => deep <= 0 || x < left || x > right || y < top || y > bottom));
    """)
    assert outside == []


@needs_node
def test_going_on_gives_the_same_view(node):
    before, after = node("""
        const ship = new Ship();
        ship.hangAt([10, 20, 30]);
        ship.drag(300, 40);
        ship.zoom(1.7);
        for (let n = 0; n < 300; n++) ship.step(16);
        const before = { ...ship.view, focus: [10, 20, 30] };
        ship.glideTo({ focus: [0, 0, 0], yaw: 9, pitch: .6, distance: 800 }, 2200);
        for (let n = 0; n < 200; n++) ship.step(16);
        ship.drag(50, 9);
        ship.glideTo(before, 1900, true);
        while (ship.glide) ship.step(16);
        say([before, { ...ship.view, distance: ship.distance }]);
    """)
    assert after["focus"] == pytest.approx(before["focus"])
    assert after["distance"] == pytest.approx(before["distance"])
    assert after["pitch"] == pytest.approx(before["pitch"])
    # A whole turn more is the same side
    assert (after["yaw"] - before["yaw"] + 3) % 6.283185307 == pytest.approx(3, abs=1e-6)


@needs_node
def test_a_way_is_a_whole_line_and_a_jump_a_dotted_one(node):
    whole, dotted, none, chosen = node("""
        const at = star => [star * 100, 0, 0];
        const stops = [{ place: 0 }, { place: 1, line: 'way' }, { place: 2, line: 'jump' }, { place: 3, line: null }];
        const legs = legsOf(stops, null, at);
        say([legs.filter(leg => leg.to[0] <= 100).length, legs.filter(leg => leg.from[0] >= 100).length, legs.filter(leg => leg.to[0] > 200).length,
            legsOf(stops, 1, at).map(leg => leg.isChosen)]);
    """)
    assert (whole, none) == (1, 0)
    assert dotted > 5
    # The line to the stop that was chosen, and the one from it
    assert all(chosen)


@needs_node
def test_a_star_stands_for_the_last_time_and_the_last_flights_are_the_brightest(node):
    stars, strong = node("""
        say([starsOf([{ place: 4, name: 'A' }, { place: 5, name: 'B' }, { place: null, name: 'C' }, { place: 4, name: 'A' }]),
            [299, 276, 200, 1].map(at => strengthOf(at, 300))]);
    """)
    assert stars == [{"place": 4, "name": "A", "at": 3, "qty": 2}, {"place": 5, "name": "B", "at": 1, "qty": 1}]
    assert strong[0] > strong[1] > strong[2] == strong[3]


@pytest.fixture
def found(visit, records, monkeypatch):
    """A journey of six stops along three albums that you do not have, and one that you have."""
    import fake_discogs

    rows = [fake_discogs._by_solo(300 + n, f"Album {n}", role="Appearance", artist=f"Dark {n}", has=10) for n in range(3)]
    rows += [fake_discogs._by_solo(310, "By who you have", role="Appearance", artist="Player 23", has=10)]
    monkeypatch.setattr(fake_discogs, "LISTS", {21: rows})
    records((31, [21], ["Rock"], [22]), (32, [23], ["Rock"], [22]), (34, [26], ["Rock"], []))


@pytest.fixture
def journey(client, found):
    for address in ("master/300", "master/301", "master/131", "master/310", "master/300"):
        assert client.post(f"/explore/{address}?kind=chosen", headers=ASK).status_code == 200


def brought(page: str) -> list:
    """The albums in the list of what is new to you: the title, and the number of the stop."""
    return re.findall(r"<cite>([^<]*)</cite><small>[^<]* · stop (\d+)</small>", page)


def test_what_you_came_by_and_do_not_have_is_there_once_the_last_first(client, journey):
    page = road(client)[0]

    # Album 0 was there twice, and the third stop is a record of yours
    assert brought(page) == [("Album 0", "5"), ("By who you have", "4"), ("Album 1", "2")]
    assert "New to you <small>3</small>" in page
    # Each leads to its stop, and two are by artists of whom there is nothing
    assert re.findall(r'class="brought-album" data-stop="(\d)"', page) == ["4", "3", "1"] and page.count("Nothing of theirs yet") == 2
    assert page.count("data-look-for") == 3


def test_an_album_that_is_gone_does_no_harm(client, journey, app_dir):
    file = app_dir / "journey.yml"
    file.write_text(file.read_text().replace("id: 301", "id: 987654"))

    assert brought(road(client)[0]) == [("Album 0", "5"), ("By who you have", "4")]


def test_without_any_there_is_one_list_and_the_same_question(client, visit):
    visit("Player 21", kind="start")
    visit("Player 23", kind="chosen")

    assert "data-show" not in road(client)[0]
    page = client.get("/explore/brought", headers=ASK).text
    assert "What you look for stays on your list." in page and "data-brought" not in page


def test_a_new_log_says_how_many_go_that_are_not_on_your_list(client, journey):
    def question() -> str:
        return client.get("/explore/brought", headers=ASK).text

    assert "You found 3 albums that are not on your list, and those go too." in question()
    client.post("/album/master/300/look_for", headers=ASK)
    client.post("/album/master/301/look_for", headers=ASK)

    page = question()
    assert "You found 1 album that is not on your list, and that one goes too." in page
    # It shows them all, with what is on your list as such
    assert len(brought(page)) == 3 and page.count("is-on-list") == 2
    client.post("/album/master/310/look_for", headers=ASK)
    assert "You found" not in question()


def test_guests_see_what_their_own_journey_brought(client, journey, monkeypatch):
    from app_explorer import explorer_page

    # As in the session of a guest, who has no journey yet
    monkeypatch.setattr(explorer_page, "is_guest", lambda: True)
    client.application.jinja_env.globals["is_guest"], before = (lambda: True), client.application.jinja_env.globals["is_guest"]
    try:
        assert brought(road(client)[0]) == []
        client.post("/explore/master/302?kind=chosen", headers=ASK)
        page, question = road(client)[0], client.get("/explore/brought", headers=ASK).text
    finally:
        client.application.jinja_env.globals["is_guest"] = before

    assert brought(page) == brought(question) == [("Album 2", "1")]
    assert "data-look-for" not in page + question
    assert "You found 1 album that is not in this collection, and that one goes too." in question
