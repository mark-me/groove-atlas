"""Tests for the sky of the explorer: what the server sends of it, and how the ship moves.

Node runs the modules, mostly ship.js and orbits.js, with a clock that only goes on when the test says so.
"""

import gzip
import json
import shutil
import subprocess
from pathlib import Path

import fake_discogs
import numpy as np
import pytest

STATIC = Path(__file__).parents[1] / "src" / "app_explorer" / "static"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(not NODE, reason="Node is not installed")
START = """
const { Ship, lineTo, matrixOf, projected, CLOSE } = await import(process.argv[1] + '/ship.js');
const { orbitsOf, onOrbit, angleAt, beltOf, onBelt } = await import(process.argv[1] + '/orbits.js');
const far = (one, other) => Math.hypot(...one.map((value, axis) => value - other[axis]));
const say = what => console.log(JSON.stringify(what));
const FRAME = 1000 / 60;
// The direction it looks in
const looks = ship => ship.focus.map((value, axis) => (value - ship.eye[axis]) / ship.distance);
"""


@pytest.fixture
def node(tmp_path):
    """Runs a script with the modules, and gives what it says."""
    # Node takes a file for a module by its package
    (tmp_path / "package.json").write_text('{"type": "module"}')
    for name in ("ship.js", "orbits.js", "sky.js", "sky_picture.js", "sheets.js", "road_view.js"):
        (tmp_path / name).write_text((STATIC / name).read_text())

    def run(script: str):
        done = subprocess.run([NODE, "--input-type=module", "-e", START + script, str(tmp_path)], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout)

    return run


@needs_node
@pytest.mark.parametrize("star", [[60, 8, -40], [-500, 300, 420], [3, -2, 1], [0, 200, 0]])
def test_the_flight_is_one_movement_without_a_jump(node, star):
    found = node(f"""
        const ship = new Ship(), star = {star};
        ship.hangAt([0, 0, 0]);
        for (let n = 0; n < 60; n++) ship.step(FRAME);
        let arrived = 0, frames = 0, moved = [], turned = [], before = [ship.eye, looks(ship)];
        ship.flyTo(star, () => {{ arrived = frames; }});
        // And two seconds after it is there
        while (!arrived || frames < arrived + 120) {{
            frames++;
            ship.step(FRAME);
            const now = [ship.eye, looks(ship)];
            moved.push(far(now[0], before[0]));
            turned.push(far(now[1], before[1]));
            before = now;
        }}
        const jerk = steps => Math.max(...steps.slice(1).map((step, n) => Math.abs(step - steps[n])));
        say({{ seconds: arrived / 60, way: far(star, [0, 0, 0]), most: Math.max(...moved), jerk: jerk(moved), turn: Math.max(...turned), twist: jerk(turned),
              last: moved[arrived - 2], after: moved[arrived], at: far(ship.focus, star), distance: ship.distance, close: CLOSE }});
    """)

    assert 6.5 <= found["seconds"] <= 10.6
    # No frame goes much faster than the one before it, also when it arrives
    assert found["jerk"] < 0.05 + found["most"] * 0.05
    assert found["last"] < 0.01 + found["most"] * 0.01 and found["after"] < 0.02
    assert found["turn"] < 0.1 and found["twist"] < 0.02
    assert found["at"] < 0.01 and abs(found["distance"] - found["close"]) < 0.01


@needs_node
def test_it_knows_where_it_is_in_the_step_in_which_it_arrives(node):
    found = node("""
        const ship = new Ship(), star = [100, 5, 50];
        ship.hangAt([0, 0, 0]);
        let at = null;
        ship.flyTo(star, () => { at = [...ship.at]; });
        while (!at) ship.step(FRAME);
        say({ at, flies: !!ship.flight, focus: ship.focus });
    """)

    assert found == {"at": [100, 5, 50], "flies": False, "focus": [100, 5, 50]}


@needs_node
def test_during_the_second_half_the_star_is_in_the_middle(node):
    found = node("""
        const ship = new Ship(), star = [-200, 60, 90];
        ship.hangAt([0, 0, 0]);
        ship.flyTo(star);
        let most = 0;
        while (ship.flight) {
            ship.step(FRAME);
            if (ship.progress !== null && ship.progress < .5) continue;
            const [x, y, deep] = projected(matrixOf(ship, 1000, 800), star, 1000, 800);
            most = Math.max(most, Math.hypot(x - 500, y - 400) + (deep > 0 ? 0 : 9999));
        }
        say(most);
    """)

    assert found < 1


@needs_node
def test_a_new_choice_during_a_flight_goes_on_from_where_it_is(node):
    found = node("""
        const ship = new Ship(), called = [];
        ship.hangAt([0, 0, 0]);
        ship.flyTo([300, 0, 0], () => called.push('first'));
        for (let n = 0; n < 200; n++) ship.step(FRAME);
        const before = ship.eye;
        ship.flyTo([0, 100, 300], () => called.push('second'));
        ship.step(FRAME);
        const jump = far(ship.eye, before);
        while (ship.flight) ship.step(FRAME);
        say({ jump, called });
    """)

    assert found["jump"] < 0.5 and found["called"] == ["second"]


@needs_node
@pytest.mark.parametrize("back_to", [0, 2])
def test_back_during_a_flight_breaks_it_off(node, back_to):
    found = node(f"""
        globalThis.matchMedia = () => ({{ matches: false }});
        const {{ Sky }} = await import(process.argv[1] + '/sky.js');
        const nothing = () => {{}}, part = () => ({{ hidden: false, append: nothing, replaceChildren: nothing, lastChild: {{}} }});
        globalThis.document = {{ createElement: part }};
        const sky = Object.assign(Object.create(Sky.prototype), {{
            ship: new Ship(), places: new Float32Array([0, 0, 0, 90, 5, 40, -60, 0, 20]), picture: {{ setWays: nothing, setRoad: nothing, setVisited: nothing }},
            planets: [], ways: [], words: part(), goal: part(), labels: part(),
        }});
        const place = (nth, album) => ({{ star: {{ nth, id: nth }}, album, planets: [], belt: [], ways: [], road: [], course: [] }});
        sky.show(place(0, 'master-1'));
        sky.fly({{ star: 1, name: 'Other', why: 'A reason' }});
        for (let n = 0; n < 60; n++) sky.ship.step(FRAME);
        const wasFlying = sky.isFlying;
        // Another album, of the star it left or of a third one
        sky.show(place({back_to}, 'master-2'));
        for (let n = 0; n < 900; n++) sky.ship.step(FRAME);
        say({{ wasFlying, isFlying: sky.isFlying, far: far(sky.ship.focus, sky.at({back_to})), hidden: [sky.words.hidden, sky.goal.hidden] }});
    """)

    assert found["wasFlying"] and not found["isFlying"]
    assert found["far"] < 0.01 and found["hidden"] == [True, True]


@needs_node
def test_a_way_to_who_you_have_is_broad_and_another_one_thin(node):
    found = node("""
        globalThis.matchMedia = () => ({ matches: false });
        const { Sky } = await import(process.argv[1] + '/sky.js');
        const nothing = () => {}, part = () => ({ hidden: false, append: nothing, replaceChildren: nothing, remove: nothing, lastChild: {} });
        globalThis.document = { createElement: part };
        const drawn = {};
        const sky = Object.assign(Object.create(Sky.prototype), {
            ship: new Ship(), places: new Float32Array([0, 0, 0, 90, 5, 40, -60, 0, 20, 30, 30, 30, -9, -50, 7]),
            picture: { setWays: lines => { drawn.thin = lines; }, setRoad: strips => { drawn.broad = strips; }, setVisited: nothing },
            planets: [], ways: [], words: part(), goal: part(), labels: part(),
        });
        const ways = [
            { star: 1, kind: 'person', name: 'Mine', isYours: true }, { star: 2, kind: 'song', name: 'Other', isYours: false },
            { star: 3, kind: 'signal', isHidden: true }, { star: 4, kind: 'course', name: 'Next', isYours: true },
        ];
        sky.show({ star: { nth: 0, id: 0 }, album: 'master-1', planets: [], belt: [], ways, road: [], course: [] });
        // A corner of a broad line has both ends first, and one of a thin line its place
        const ends = (numbers, step, from) => [...new Set(Array.from({ length: numbers.length / step }, (_, nth) => numbers.slice(nth * step + from, nth * step + from + 3).join()))];
        const there = { broad: ends(drawn.broad, 11, 3), thin: ends(drawn.thin, 7, 0), colours: ends(drawn.thin, 7, 3) };
        const labels = sky.ways.map(({ className, textContent }) => [className, textContent]);
        sky.fly({ star: 1, name: 'Mine', why: 'A reason' });
        say({ ...there, labels, flying: [drawn.broad.length, drawn.thin.length] });
    """)

    assert found["broad"] == ["90,5,40", "0,0,0"] and found["thin"] == ["0,0,0", "-60,0,20", "30,30,30", "-9,-50,7"]
    # Blue-grey, coral and green
    assert found["colours"] == ["0.5,0.8,0.86", "1,0.4,0.35", "0.26,0.8,0.78"]
    assert found["labels"] == [["sky-way is-person is-yours", "Mine"], ["sky-way is-song", "Other"], ["sky-way is-signal", "?"], ["sky-way is-course", "Next"]]
    assert found["flying"] == [0, 0]


@needs_node
def test_the_name_of_a_way_behind_you_is_where_its_line_goes(node):
    found = node("""
        const ship = new Ship(), middle = [640, 400];
        ship.hangAt([0, 0, 0]);
        for (let n = 0; n < 60; n++) ship.step(FRAME);
        const matrix = matrixOf(ship, 1280, 800), on = place => projected(matrix, place, 1280, 800);
        let behind = 0, same = 0, before = 0, exact = 0;
        for (let n = 0; n < 400; n++) {
            const place = [Math.sin(n * 1.7) * 80, Math.cos(n * 2.3) * 40, Math.sin(n * 3.1 + 1) * 80], [x, y, deep] = on(place);
            const [left, top] = lineTo(matrix, [0, 0, 0], place, 1280, 800);
            if (deep > 1) {
                before++;
                exact += Math.hypot(left - x, top - y) < 1;
            } else if (deep < -1) {
                behind++;
                // Another point of the line that is still in view, halfway to where it passes the ship
                const start = on([0, 0, 0])[2], [near, high] = on(place.map(value => value * start / (start - deep) / 2));
                const [a, b] = [[near - middle[0], high - middle[1]], [left - middle[0], top - middle[1]]];
                same += (a[0] * b[0] + a[1] * b[1]) / Math.hypot(...a) / Math.hypot(...b) > .99;
            }
        }
        say({ behind, same, before, exact });
    """)

    assert found["behind"] > 100 and found["same"] == found["behind"]
    assert found["before"] > 100 and found["exact"] == found["before"]


@needs_node
def test_without_movement_you_are_there_at_once_and_nothing_turns(node):
    found = node("""
        const ship = new Ship(true);
        ship.hangAt([0, 0, 0]);
        ship.flyTo([300, 50, 0]);
        ship.step(FRAME);
        const there = !ship.flight, yaw = ship.yaw;
        for (let n = 0; n < 60; n++) ship.step(FRAME);
        say({ there, still: ship.yaw === yaw });
    """)

    assert found == {"there": True, "still": True}


@needs_node
def test_after_a_window_was_away_the_flight_goes_on_and_is_not_skipped(node):
    assert node("""
        const ship = new Ship();
        ship.hangAt([0, 0, 0]);
        ship.flyTo([300, 50, 0]);
        ship.step(600000);
        say(ship.progress);
    """) < 0.05


@needs_node
def test_it_turns_to_the_ways_slowly_and_gets_there(node):
    found = node("""
        const ship = new Ship();
        ship.hangAt([0, 0, 0]);
        const from = ship.yaw;
        ship.turnTo(from + 2);
        let fastest = 0;
        const first = (ship.step(FRAME), ship.yaw - from);
        for (let n = 0, last = ship.yaw; n < 900; n++, last = ship.yaw) { ship.step(FRAME); fastest = Math.max(fastest, ship.yaw - last); }
        say({ first, fastest, way: ship.yaw - from });
    """)

    assert found["first"] < 0.002 and found["fastest"] < 0.02
    # It also turns a little by itself
    assert 1.9 < found["way"] < 2.5


@needs_node
def test_the_oldest_album_is_closest_and_the_belt_is_outside_all_planets(node):
    found = node("""
        const planets = [1990, 1970, null, 1980].map(year => ({ year }));
        const orbits = orbitsOf(planets, 7), star = [10, 20, 30];
        const belt = beltOf(Array.from({ length: 300 }, (_, n) => ({ id: 1000 + n * 7 })), orbits);
        const again = beltOf(Array.from({ length: 300 }, (_, n) => ({ id: 1000 + n * 7 })), orbits);
        const radii = orbits.map(orbit => orbit.radius);
        const third = belt.dots.slice(0, 100), last = belt.dots.slice(-100), mean = dots => dots.reduce((sum, dot) => sum + dot.radius, 0) / dots.length;
        say({ order: [1, 3, 0, 2].map(n => radii[n]), fastest: orbits[1].speed > orbits[0].speed, same: JSON.stringify(belt) === JSON.stringify(again),
              inside: Math.min(...belt.dots.map(dot => dot.radius)) - Math.max(...radii), outside: belt.outside - Math.max(...belt.dots.map(dot => dot.radius)),
              old: mean(third) < mean(last), on: far(onOrbit(orbits[0], angleAt(orbits[0], 500), star, 1), star) });
    """)

    assert found["order"] == sorted(found["order"]) and found["fastest"] and found["same"] and found["old"]
    assert found["inside"] > 0.5 and found["outside"] > 0
    assert 2.9 < found["on"] < 3.2


@pytest.fixture
def universe(load, monkeypatch):
    rows = [fake_discogs._by_solo(300 + n, f"Album {n}", role="Appearance", artist=f"Dark {n}", has=10 * n) for n in range(8)]
    monkeypatch.setattr(fake_discogs, "LISTS", {5: rows})
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", rows)
    load(14)


def test_the_browser_gets_each_star_where_the_load_put_it(universe, client, query):
    about = client.get("/explore/sky").json
    answer = client.get(f"/explore/stars?v={about['version']}")
    sent = np.frombuffer(gzip.decompress(answer.data), "<i2").reshape(5, about["qty"])
    stars = query("SELECT nth, x, y, z, qty_own, qty_ties, genre FROM star ORDER BY nth")

    assert answer.headers["Content-Encoding"] == "gzip" and "immutable" in answer.headers["Cache-Control"]
    assert len(stars) == about["qty"] == 9
    for nth, *place, own, ties, _ in stars:
        assert np.allclose(sent[:3, nth] * about["step"], place, atol=about["step"])
        assert sent[3, nth] >> 8 == ties and sent[4, nth] >> 8 == own
    assert [(one["nth"], one["name"], one["qty"]) for one in about["own"]] == [(0, "Solo", 1)]
    assert about["genres"][sent[3, 0] & 255] == stars[0][-1]
    # An old address is not kept for a year
    assert client.get("/explore/stars?v=old").headers["Cache-Control"] == "no-store"


def test_a_light_says_who_it_is(universe, client, query):
    [(nth, id_star)] = query("SELECT nth, id_star FROM star WHERE name = 'Dark 3'")

    assert client.get(f"/explore/light/{nth}").json == {"nth": nth, "id": id_star, "name": "Dark 3", "qty": 0, "year": 1990}
    assert client.get("/explore/light/99").status_code == 404


def _here(page: str) -> dict:
    return json.loads(page.partition('id="sky-here">')[2].partition("</script>")[0])


def test_the_page_says_where_to_fly_and_not_who_the_signal_is(universe, client, query):
    here = _here(client.get("/explore/master/114").text)
    names = dict(query("SELECT nth, name FROM star"))

    assert here["star"]["nth"] == 0 and here["album"] == "master-114" and [one["isHere"] for one in here["planets"]] == [True]
    assert len(here["ways"]) == 5 and here["road"] == []
    for way in here["ways"]:
        assert way["from"] == "Fourth"
        if way.get("isHidden"):
            assert "Dark" not in json.dumps(way) and "Album" not in json.dumps(way) and "isYours" not in way
        else:
            assert way["isYours"] is (way["name"] == "Solo") and way["name"] == names[way["star"]] and way["to"].startswith("Album")
    assert any(way.get("isHidden") for way in here["ways"])


def test_the_road_has_a_line_only_where_a_way_led(universe, client, query):
    ask = {"X-Groove-Atlas": "1"}
    client.post("/explore/master/114?kind=start", headers=ask)
    client.post("/explore/master/301?kind=person&person=5&at=master-114", headers=ask)
    page = client.post("/explore/master/302?kind=chosen", headers=ask).text
    nth = {name: nth for nth, name in query("SELECT nth, name FROM star")}

    assert _here(page)["road"] == [[nth["Solo"], True], [nth["Dark 1"], False], [nth["Dark 2"], True]]
    # And a stop says where to fly back to
    assert f'data-back="{nth["Dark 1"]}"' in page


def test_without_stars_there_is_no_sky(load, client, monkeypatch):
    monkeypatch.setattr(fake_discogs, "LISTS", {5: [fake_discogs._by_solo(114, "Fourth")]})
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", [fake_discogs._by_solo(114, "Fourth")])
    load(14)

    assert client.get("/explore/sky").status_code == client.get("/explore/stars").status_code == 404
