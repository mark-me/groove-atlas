"""Tests for putting a track in a set on your way through the explorer: which track a video is of, and the window."""

import re

import fake_discogs
import pytest
import yaml

ASK = {"X-Groove-Atlas": "1", "HX-Request": "true"}
KIND_OF_BLUE = ["So What", "Freddie Freeloader", "Blue In Green", "All Blues", "Flamenco Sketches", "Flamenco Sketches (Alternate Take)"]
SABBATH = ["Black Sabbath", "The Wizard", "N.I.B."]


@pytest.fixture
def named(app_dir):
    """The title of the track that a video names, None when it names none or more than one."""
    from app_explorer.analytics.sets import heard_track

    def find(title: str, titles: list, by: str, record: str) -> str | None:
        place = heard_track(title, [{"title": one} for one in titles], by, record)
        return None if place is None else titles[place]

    return find


@pytest.mark.parametrize(
    ("title", "track"),
    [
        ("Miles Davis - So What (Official Audio)", "So What"),
        ("So What", "So What"),
        ("MILES DAVIS: Blue in Green [1959]", "Blue In Green"),
        ("Miles Davis - Flamenco Sketches (Official Audio)", "Flamenco Sketches"),
        ("Miles Davis - Flamenco Sketches (Alternate Take) - 1959", "Flamenco Sketches (Alternate Take)"),
        ("Kind Of Blue - All Blues, by Miles Davis", "All Blues"),
        # None, more than one, or all of them
        ("Miles Davis live in Stockholm", None),
        ("So What / All Blues", None),
        ("Miles Davis - So What (Full Album)", None),
        ("", None),
    ],
)
def test_the_track_is_the_one_that_the_title_of_a_video_names(named, title, track):
    assert named(title, KIND_OF_BLUE, "Miles Davis", "Kind Of Blue") == track


@pytest.mark.parametrize(
    ("title", "track"),
    [("Black Sabbath - N.I.B.", "N.I.B."), ("Black Sabbath - Black Sabbath", "Black Sabbath"), ("Black Sabbath", "Black Sabbath"), ("Black Sabbath - The Wizard (Black Sabbath)", "The Wizard")],
)
def test_a_track_with_the_name_of_the_artist_or_the_record_gives_way(named, title, track):
    assert named(title, SABBATH, "Black Sabbath", "Black Sabbath") == track


def test_two_tracks_of_one_name_are_not_clear_and_each_artist_is_taken_out(named):
    assert named("Solo - Intro", ["Intro", "Song", "Intro"], "Solo", "Record") is None
    assert named("Ann & Bob - Song", ["Ann", "Song"], "Ann, Bob", "Record") == "Song"


@pytest.fixture
def universe(load, monkeypatch):
    """Solo (5) has release 14, and is on an album by someone else."""
    rows = [fake_discogs._by_solo(301, "Album 1", role="Appearance", artist="Dark (2)", has=10)]
    monkeypatch.setattr(fake_discogs, "LISTS", {5: rows})
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", rows)
    load(14)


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


@pytest.fixture
def kept(app_dir):
    return lambda: yaml.safe_load((app_dir / "sets.yml").read_text())


def choices(window: str) -> list:
    """The titles to choose from, with a star at the one that is chosen."""
    found = re.findall(r'name="place" value="\d+" required( checked)?.*?<b>(.*?)(?:<small>.*?)?</b>', window)
    return [title + "*" * bool(chosen) for chosen, title in found]


def test_what_you_hear_is_chosen_already(universe, client, query):
    title = query("SELECT title FROM release_tracks WHERE id_release = 14 AND position != '' ORDER BY rowid")[0][0]
    window = client.get("/set_track", query_string={"type": "master", "id": 114, "heard": f"Solo - {title} (Official Audio)", "seconds": 200}).text

    assert f"{title}*" in choices(window) and "You hear this one" in window and "does not say which track" not in window
    # The video itself is the last choice
    assert choices(window)[-1] == f"Solo - {title} (Official Audio)"
    window = client.get("/set_track", query_string={"type": "master", "id": 114, "heard": "Solo in a studio"}).text
    assert not [one for one in choices(window) if one.endswith("*")] and "That does not say which track it is" in window


def test_the_name_of_the_video_can_go_in_with_its_length(universe, client, kept):
    form = {"type": "release", "id": 14, "heard": "Solo in a studio", "seconds": 200}
    last = len(choices(client.get("/set_track", query_string=form).text)) - 1
    answer = client.post("/set_track", headers=ASK, data=form | {"set": "", "place": last})

    assert answer.status_code == 200 and "data-added" in answer.text
    [track] = kept()[0]["tracks"]
    assert (track["title"], track["position"], track["seconds"], track["is_estimate"], track["id"]) == ("Solo in a studio", "", 200, True, 14)


def test_a_record_you_do_not_have_goes_in_only_after_you_allow_it(universe, client, asked, kept, app_dir):
    asked.answer = {"videos": None, "tracklist": [{"position": "", "title": "Side one"}, {"position": "A1", "title": "First", "duration": "3:20"}]}
    window = client.get("/set_track?type=master&id=301&heard=Dark+-+First").text

    assert choices(window) == ["First*", "Dark - First"] and "<b>Album 1</b>, Dark<" in window and 'name="allow"' in window
    form = {"type": "master", "id": 301, "set": "", "place": 0}
    assert "You do not have this record." in client.post("/set_track", headers=ASK, data=form).text
    assert not (app_dir / "sets.yml").exists()
    client.post("/set_track", headers=ASK, data=form | {"allow": 1})
    [one] = kept()
    assert one["others"] and one["tracks"][0]["title"] == "First" and one["tracks"][0]["seconds"] == 200
    # One question for the sound and the window together
    client.get("/explore/sound/master/301")
    assert asked == [("master", 301)]


def test_without_an_answer_of_discogs_the_window_says_so(universe, client, asked):
    answer = client.get("/set_track?type=master&id=301", headers=ASK)

    assert answer.status_code == 404 and "Discogs does not answer" in answer.text and "<" not in answer.text
    # What nobody of yours is on is not asked for
    assert client.get("/set_track?type=master&id=999", headers=ASK).status_code == 404 and asked == [("master", 301)]


def test_the_explorer_has_the_window_and_the_sound_says_which_record_it_is(universe, client, asked):
    asked.answer = {"videos": [{"uri": "https://www.youtube.com/watch?v=aaaaaaaaaaa", "title": "First", "duration": 200}]}
    page = client.get("/explore/master/301").text

    assert 'id="set-window"' in page and re.search(r'id="add-album" hidden data-set-window="/set_track\?type=master&amp;id=301"', page)
    [track] = client.get("/explore/sound/master/301").json["tracks"]
    assert (track["type"], track["id_album"], track["seconds"]) == ("master", 301, 200)
