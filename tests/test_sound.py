"""Tests for the sound of the explorer: what there is to hear at a place, and how loud it is from where the ship is.

Node runs the modules crossing.js and ship.js, with a clock and a player of the test. YouTube and Discogs are never asked.
"""

import json
import shutil
import subprocess
from pathlib import Path

import fake_discogs
import pytest

from db_operations import DBStorage

STATIC = Path(__file__).parents[1] / "src" / "app_explorer" / "static"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(not NODE, reason="Node is not installed")
START = """
const { Crossing } = await import(process.argv[1] + '/crossing.js');
const { Ship } = await import(process.argv[1] + '/ship.js');
const say = what => console.log(JSON.stringify(what));
const STEP = 50;
const ship = new Ship(), made = [], shown = [];
ship.hangAt([0, 0, 0]);
// A track plays so many milliseconds after it is asked for, or fails, or never says anything
const plays = {};
const sound = new Crossing({
    flying: () => ship.flight, loud: 100, onChange: state => shown.push(state),
    make(track, hooks) {
        const player = { id: track.id, loud: 0, isMuted: true, isGone: false, hooks, volume: loud => { player.loud = loud; }, unmute: () => { player.isMuted = false; }, remove: () => { player.isGone = true; } };
        made.push(player);
        const does = plays[track.id] ?? 0;
        if (does === 'fails') later.push([now, hooks.onFailed]);
        else if (does !== 'silent') later.push([now + does, hooks.onPlaying]);
        return player;
    },
});
let now = 0, later = [];
const step = () => {
    now += STEP;
    const due = later.filter(([at]) => at <= now);
    later = later.filter(([at]) => at > now);
    due.forEach(([, call]) => call());
    ship.step(STEP);
    sound.step(STEP);
};
const wait = time => { for (let passed = 0; passed < time; passed += STEP) step(); };
const tracks = (...ids) => ids.map(id => ({ id }));
const heard = id => made.filter(player => player.id === id && !player.isGone).reduce((most, player) => Math.max(most, player.isMuted ? 0 : player.loud), 0);
const open = () => made.filter(player => !player.isGone).map(player => player.id);
// At a star, with its track at full strength
const begin = () => { sound.give(tracks('old')); wait(6000); };
const fly = () => { ship.flyTo([300, 10, 40], () => {}); sound.leave(); };
"""


@pytest.fixture
def node(tmp_path):
    """Runs a script with the modules, and gives what it says."""
    (tmp_path / "package.json").write_text('{"type": "module"}')
    for name in ("ship.js", "crossing.js"):
        (tmp_path / name).write_text((STATIC / name).read_text())

    def run(script: str):
        done = subprocess.run([NODE, "--input-type=module", "-e", START + script, str(tmp_path)], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout)

    return run


@needs_node
def test_what_you_leave_gets_softer_from_the_departure_and_the_new_one_is_full_on_arrival(node):
    found = node("""
        begin();
        const before = heard('old');
        plays.new = 1500;
        fly();
        sound.give(tracks('new'));
        const steps = [];
        while (ship.flight) { const part = ship.flight.part; step(); steps.push([part, heard('old'), heard('new')]); }
        wait(1000);
        say({ before, steps, after: [heard('old'), heard('new')], open: open() });
    """)

    old, new = [one[1] for one in found["steps"]], [one[2] for one in found["steps"]]
    assert found["before"] == 100 and old == sorted(old, reverse=True) and old[20] < 95
    assert new == sorted(new) and new[-1] >= 97
    # Halfway both are far away
    halfway = next(one for one in found["steps"] if one[0] >= 0.5)
    assert 20 <= halfway[1] <= 45 and 20 <= halfway[2] <= 45
    assert found["after"] == [0, 100] and found["open"] == ["new"]


@needs_node
def test_a_slow_track_slows_the_ship_and_leaves_no_silence(node):
    found = node("""
        const time = () => { const from = now; while (ship.flight) step(); return now - from; };
        begin();
        fly();
        sound.give(tracks('quick'));
        const usual = time();
        wait(3000);
        plays.slow = 8500;
        ship.flyTo([0, 0, 0], () => {});
        sound.leave();
        sound.give(tracks('slow'));
        const from = now, least = [];
        while (ship.flight) { step(); if (now - from < 8500) least.push(heard('quick')); }
        const late = now - from;
        wait(3000);
        say({ usual, late, least: Math.min(...least), after: [heard('quick'), heard('slow')], problem: shown.at(-1).problem });
    """)

    assert 2500 < found["late"] - found["usual"] <= 5600
    assert found["least"] >= 20 and found["after"] == [0, 100] and found["problem"] is None


@needs_node
def test_without_any_sound_what_you_left_fades_and_the_ship_waits_no_more_after_two(node):
    found = node("""
        begin();
        plays.one = plays.two = plays.three = 'silent';
        const problems = [];
        sound.leave(); sound.give(tracks('one')); wait(8000);
        const before = heard('old');
        wait(6000);
        problems.push(shown.at(-1).problem);
        sound.leave(); sound.give(tracks('two')); wait(10000);
        problems.push(shown.at(-1).problem);
        fly();
        const waits = ship.flight.isWaiting;
        sound.give(tracks('three'));
        wait(20000);
        sound.leave(); sound.give(tracks('four')); wait(5000);
        problems.push(shown.at(-1).problem);
        ship.flyTo([0, 0, 0], () => {});
        sound.leave();
        say({ before, problems, waits, again: ship.flight.isWaiting, heard: heard('four'), open: open() });
    """)

    assert found["before"] == 100 and found["problems"] == ["late", "refuses", None]
    assert found["waits"] is False and found["again"] is True
    assert found["heard"] == 100 and found["open"] == ["four"]


@needs_node
def test_a_track_that_fails_is_followed_by_the_next_five_at_most(node):
    found = node("""
        for (const id of 'abcdefgh') plays[id] = 'fails';
        plays.y = 'fails';
        sound.give(tracks(...'abcdefgh')); wait(3000);
        const tried = made.length, problem = shown.at(-1).problem;
        sound.give(tracks('y', 'z')); wait(5000);
        say({ tried, problem, open: open(), heard: heard('z') });
    """)

    assert found == {"tried": 5, "problem": "fails", "open": ["z"], "heard": 100}


@needs_node
def test_a_player_that_is_gone_says_nothing_any_more(node):
    found = node("""
        plays.first = plays.second = 3000;
        sound.give(tracks('first')); wait(500);
        const late = made[0];
        sound.leave(); sound.give(tracks('second')); wait(500);
        late.hooks.onPlaying(); late.hooks.onFailed(); late.hooks.onEnded();
        wait(9000);
        say({ made: made.map(one => one.id), isMuted: late.isMuted, open: open(), heard: heard('second') });
    """)

    assert found == {"made": ["first", "second"], "isMuted": True, "open": ["second"], "heard": 100}


@needs_node
def test_without_a_flight_the_two_cross_in_four_seconds(node):
    found = node("""
        begin();
        sound.leave(); sound.give(tracks('new'));
        const both = [];
        for (let passed = 0; passed < 4000; passed += STEP) { step(); both.push((heard('old') / 100) ** 2 + (heard('new') / 100) ** 2); }
        say({ least: Math.min(...both), most: Math.max(...both), open: open() });
    """)

    # Together they stay about as loud
    assert 0.9 < found["least"] <= found["most"] < 1.1 and found["open"] == ["new"]


@needs_node
def test_the_same_track_goes_on_and_a_flight_that_breaks_off_leaves_it(node):
    found = node("""
        begin();
        fly(); sound.give(tracks('old'));
        const on = [];
        while (ship.flight) { step(); on.push(heard('old')); }
        wait(3000);
        const after = heard('old');
        fly(); wait(3000);
        ship.hangAt([0, 0, 0]);
        sound.goBack(); wait(5000);
        say({ least: Math.min(...on), after, back: heard('old'), made: made.length });
    """)

    assert found["least"] >= 34 and found["after"] == 100 and found["back"] == 100 and found["made"] == 1


@needs_node
def test_quiet_leaves_no_player_and_the_ship_does_not_wait(node):
    found = node("""
        begin();
        sound.setQuiet(true); wait(2000);
        const quiet = open();
        fly();
        const waits = ship.flight.isWaiting;
        sound.give(tracks('new')); wait(12000);
        const still = made.length;
        sound.setQuiet(false); wait(5000);
        say({ quiet, waits, still, heard: heard('new'), shown: shown.at(-1).track.id });
    """)

    assert found == {"quiet": [], "waits": False, "still": 1, "heard": 100, "shown": "new"}


@needs_node
def test_closing_a_video_that_does_not_play_yet_leaves_no_player(node):
    found = node("""
        plays.late = 3000;
        sound.give(tracks('late')); wait(500);
        sound.setQuiet(true);
        const at_once = open();
        made[0].hooks.onPlaying();
        wait(5000);
        say({ at_once, open: open(), made: made.length, isMuted: made[0].isMuted });
    """)

    assert found == {"at_once": [], "open": [], "made": 1, "isMuted": True}


@needs_node
def test_a_place_without_a_track_is_silent(node):
    found = node("begin(); sound.leave(); sound.give([]); wait(5000); say({ open: open(), track: shown.at(-1).track });")

    assert found == {"open": [], "track": None}


@pytest.fixture
def universe(load, monkeypatch):
    """Solo (5) has release 14, and is on albums by others."""
    rows = [fake_discogs._by_solo(300 + n, f"Album {n}", role="Appearance", artist=f"Dark {n}", has=10 + n) for n in range(4)]
    rows.append(fake_discogs._by_solo(400, "Second", role="Appearance", artist="Dark 0", has=5))
    monkeypatch.setattr(fake_discogs, "LISTS", {5: rows})
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", rows)
    load(14)


@pytest.fixture
def videos(app_dir):
    """Puts videos with a record of the collection: of each the id at YouTube, the title and the seconds."""

    def put(id_release: int, *rows: tuple) -> None:
        db = DBStorage(str(app_dir / "collection.db"))
        db.execute_sql(f"DELETE FROM release_videos WHERE id_release = {id_release}")
        for id_video, title, seconds in rows:
            db.execute_sql(f"INSERT INTO release_videos VALUES ({id_release}, 'https://www.youtube.com/watch?v={id_video}', '{title}', {seconds}, now())")

    return put


@pytest.fixture
def asked(app_dir, monkeypatch):
    """What Discogs is asked for, and what it answers: `asked.answer`."""
    from app_explorer import asked_albums

    class Asked(list):
        answer = None

    asked = Asked()
    monkeypatch.setattr(asked_albums, "_answers", {})
    monkeypatch.setattr(asked_albums, "use_keys", lambda settings: None)
    monkeypatch.setattr(asked_albums.discogs, "album", lambda *key: asked.append(key) or asked.answer)
    return asked


def tracks(client, address: str) -> list:
    answer = client.get(f"/explore/sound/{address}")
    assert answer.status_code == 200
    return answer.json["tracks"]


def test_of_an_artist_you_have_the_best_known_track_plays(universe, client, videos, asked):
    videos(
        14, ("aaaaaaaaaaa", "Solo - Something (Live)", 200), ("bbbbbbbbbbb", "Fourth [Full Album]", 2400), ("ccccccccccc", "Solo - Fourth", 300),
        ("ddddddddddd", "Solo - Fourth (Remaster)", 300), ("eeeeeeeeeee", "Solo - Something else", 100),
    )
    found = tracks(client, "master/114")

    assert [track["id"] for track in found][0] == "ccccccccccc"
    # Each track once, and not the whole album
    assert not {"bbbbbbbbbbb", "ddddddddddd"} & {track["id"] for track in found}
    assert found[0] | {"title": ""} == {"id": "ccccccccccc", "title": "", "start": 35, "album": "Fourth", "by": "Solo", "who": "Solo", "is_new": False, "type": "master", "id_album": 114, "seconds": 300}
    assert found[1]["start"] == 20 and asked == []


def test_the_second_name_on_a_record_counts_too(universe, client, videos, asked, app_dir):
    videos(14, ("aaaaaaaaaaa", "A track", 200))
    db = DBStorage(str(app_dir / "collection.db"))
    # The record is at the star of someone else, and Solo is on it as well
    db.execute_sql("UPDATE star_album SET id_star = (SELECT id_star FROM star WHERE name = 'Dark 0') WHERE type = 'master' AND id_album = 114")
    db.execute_sql("UPDATE star_album SET id_star = (SELECT id_star FROM star_person WHERE id_artist = 5) WHERE type = 'master' AND id_album = 300")
    found = tracks(client, "master/300")

    assert [(track["id"], track["who"], track["by"]) for track in found] == [("aaaaaaaaaaa", "Solo", "Dark 0")]


def test_the_list_of_best_known_tracks_comes_first(universe, client, videos, asked, monkeypatch):
    from app_explorer.analytics import sound

    monkeypatch.setattr(sound, "_best_known", lambda: {"solo": ["small song", "one"]})
    videos(14, ("aaaaaaaaaaa", "Fourth", 300), ("bbbbbbbbbbb", "Nobody is the one of them all", 300), ("ccccccccccc", "One", 300), ("ddddddddddd", "Solo: Small Song", 300))

    assert [track["id"] for track in tracks(client, "master/114")][:3] == ["ddddddddddd", "ccccccccccc", "aaaaaaaaaaa"]


def test_every_artist_on_the_list_has_a_track(app_dir):
    from app_explorer.analytics.sound import _best_known

    best = _best_known()
    assert len(best) > 100 and all(titles and all(titles) for titles in best.values())


def test_discogs_is_asked_once_for_an_album_you_land_on(universe, client, videos, asked):
    videos(14)
    asked.answer = {"videos": [
        {"uri": "https://www.youtube.com/watch?v=aaaaaaaaaaa", "title": "An interview", "duration": 200},
        {"uri": "https://www.youtube.com/watch?v=bbbbbbbbbbb", "title": "Album 1", "duration": 0},
        {"uri": "https://www.youtube.com/watch?v=ccccccccccc", "title": "Album 1, not here", "duration": 200, "embed": False},
    ]}
    client.get("/explore/master/114")
    first, second = tracks(client, "master/301"), tracks(client, "master/301")

    # Not for the ways, and not again
    assert asked == [("master", 301)] and first == second
    assert [(track["id"], track["is_new"], track["start"]) for track in first] == [("bbbbbbbbbbb", True, 25), ("aaaaaaaaaaa", True, 35)]


@pytest.mark.parametrize("answer", [None, {}, {"videos": None}])
def test_without_a_video_of_the_album_you_hear_who_you_travel_along_with(universe, client, videos, asked, answer):
    videos(14, ("aaaaaaaaaaa", "Something", 200))
    asked.answer = answer
    found = tracks(client, "master/301?person=5")

    assert [(track["id"], track["who"], track["is_new"]) for track in found] == [("aaaaaaaaaaa", "Solo", False)]
    # No answer is asked for again, and an album without videos is not
    tracks(client, "master/301")
    assert len(asked) == (2 if answer is None else 1)


def test_of_an_album_that_was_chosen_its_own_track_plays(universe, client, videos, asked):
    videos(14, ("aaaaaaaaaaa", "Something", 200))

    assert [track["id"] for track in tracks(client, "master/114?album=1")] == ["aaaaaaaaaaa"] and asked == []


def test_you_can_travel_on_without_an_answer(universe, client, videos, asked):
    videos(14)

    assert tracks(client, "master/301") == []
    assert client.get("/explore/master/301").status_code == 200
    assert client.get("/explore/sound/master/999").status_code == 404


def test_a_page_does_not_wait_long_for_discogs(app_dir, monkeypatch):
    from discogs_client import models
    from discogs_client.exceptions import HTTPError
    from requests.exceptions import ConnectionError

    from app_explorer.discogs_extractor import Discogs

    discogs = Discogs(str(app_dir / "secrets.yml"), "", "key", "secret")
    assert discogs.album("master", 1) is None
    discogs.user_secrets_file.write_secrets({"name": "N", "user": "u", "token": "its token", "secret": "s", "key": "key"})
    clients = []

    def refresh(model):
        clients.append(model.client)
        raise problems.pop()

    monkeypatch.setattr(models.Master, "refresh", refresh)
    problems = [HTTPError("Too many", 429), ConnectionError(), HTTPError("Gone", 404)]

    assert [discogs.album("master", 1) for _ in range(3)] == [{}, None, None]
    # With the access of the owner, as a load
    assert not any(client.backoff_enabled for client in clients) and clients[0]._fetcher.client.resource_owner_key == "its token"
    discogs.use_keys(None, None)
    assert discogs.album("master", 1) is None and len(clients) == 3


def test_what_discogs_tells_on_the_way_is_said_after_landing_and_kept(universe, client, asked, app_dir):
    import yaml

    ask = {"X-Groove-Atlas": "1"}
    asked.answer = {"videos": [], "tracklist": [
        {"position": str(nth), "title": title, "extraartists": [{"id": 5, "name": "Solo", "role": "Written-By"}]} for nth, title in enumerate(("Misty", "Later"), 1)
    ]}
    client.post("/explore/master/114?kind=start", headers=ask)
    way = "/explore/master/301?kind=person&person=5&at=master-114"

    # Before the answer, and after it. The stop is the same one
    first = client.post(way, headers=ask).text
    sound = client.get("/explore/sound/master/301?person=5").json
    then = client.post(way, headers=ask).text
    stops = yaml.safe_load((app_dir / "journey.yml").read_text())

    assert "Solo wrote" not in first and sound["tells"] is True
    said = "Solo wrote “Misty” and 1 more on this record"
    assert then.count(said) == 2 and asked == [("master", 301)]
    assert len(stops) == 2 and stops[1]["tie"]["did"] == ["made", "wrote"] and stops[1]["tie"]["there"] == {"title": "Misty", "qty": 2}
    # Another album there leaves it as it is, and opening it again asks nothing
    client.post("/explore/master/302?kind=chosen", headers=ask)
    assert said in client.get("/explore/road", headers=ask).text and len(asked) == 1


def test_a_late_answer_keeps_that_the_way_began_at_another_album(universe, client, asked, app_dir):
    import yaml

    ask = {"X-Groove-Atlas": "1"}
    asked.answer = {"videos": [], "tracklist": [{"position": "1", "title": "Misty", "extraartists": [{"id": 5, "name": "Solo", "role": "Written-By"}]}]}
    client.post("/explore/master/400?kind=start", headers=ask)
    way = "/explore/master/301?kind=person&person=5&at=master-300"

    first = client.post(way, headers=ask).text
    client.get("/explore/sound/master/301?person=5")
    then = client.post(way, headers=ask).text
    stop = yaml.safe_load((app_dir / "journey.yml").read_text())[-1]

    assert "also by Dark 0" in first and "also by Dark 0" in then
    assert stop["at"]["also_by"] == "Dark 0" and stop["tie"]["there"] == {"title": "Misty", "qty": 1}


@pytest.mark.parametrize("answer", [None, {}, {"tracklist": [{"title": "Misty", "extraartists": [{"id": 9, "role": "Guitar"}, {"id": 5, "role": "Photography By"}]}]}])
def test_without_an_answer_about_them_the_sentence_stays(universe, client, asked, answer):
    asked.answer = answer
    sound = client.get("/explore/sound/master/301?person=5").json

    assert sound["tells"] is False
    assert "Solo is named on a record by" in client.get("/explore/master/301?kind=person&person=5&at=master-114").text
