"""Tests for the sets: tracks to play after each other, with when each begins and what ties it to the one before."""

import re

import fake_discogs
import pytest
import yaml

ASK = {"X-Groove-Atlas": "1", "HX-Request": "true"}


@pytest.fixture
def shelf(records):
    """Three records by others: Player 90 is on the first two, and Player 91 on the last two."""
    records((1001, [501], [], [90]), (1002, [502], [], [90, 91]), (1003, [503], [], [91]))


@pytest.fixture
def post(client):
    return lambda address, **form: client.post(address, data=form, headers=ASK)


@pytest.fixture
def kept(app_dir):
    """The sets in the file."""
    return lambda: yaml.safe_load((app_dir / "sets.yml").read_text())


@pytest.fixture
def a_set(shelf, post):
    """A set with the second track of each of the three records: A2, which takes 3:10."""
    for id_release in (1001, 1002, 1003):
        post("/set_track", type="release", id=id_release, place=1, **({} if id_release == 1001 else {"set": 1}))


def titles(page: str) -> list:
    """The record and the time of each track on the page of a set."""
    return re.findall(r'class="set-track".*?<a href="/collection_item/(\d+)">.*?class="set-when"><b>(.*?)</b>', page, re.S)


def ties(page: str) -> list:
    return re.findall(r'class="set-tie[^>]*><span>(.*?)</span>', page)


def test_the_first_track_makes_a_set_and_the_next_one_goes_in_it(shelf, client, post, kept):
    assert "Nothing in it yet" not in client.get("/sets").text

    answer = post("/set_track", type="release", id=1001, place=1)

    assert answer.headers["HX-Trigger"] == "set-changed"
    assert [(one["id"], [track["title"] for track in one["tracks"]]) for one in kept()] == [(1, ["Two"])]
    assert kept()[0]["tracks"][0] == {
        "key": 1, "type": "release", "id": 1001, "title": "Two", "position": "A2", "seconds": 190, "is_estimate": False, "record": "Record 1001", "by": "Player 501",
    }
    # The window then has that set chosen
    assert '<option value="1" selected>' in client.get("/set_track?type=release&id=1002").text


def test_the_page_says_when_each_track_begins_and_what_ties_it_to_the_one_before(a_set, client, post):
    post("/set/1/about", starts="23:55")

    page = client.get("/set/1").text

    assert titles(page) == [("1001", "23:55"), ("1002", "23:58"), ("1003", "00:01")]
    assert "Ends at 00:04" in page
    assert ties(page) == ["Player 90 plays drums on both", "Player 91 plays drums on both"]


def test_a_length_that_is_not_known_counts_as_four_minutes_and_makes_the_times_about(shelf, client, post):
    # The first track of the made-up records has no length
    post("/set_track", type="release", id=1001, place=0)
    post("/set_track", type="release", id=1002, place=1, set=1)

    page = client.get("/set/1").text

    assert titles(page) == [("1001", "20:00"), ("1002", "±20:04")]
    assert "Of 1 the length is not known: it counts as four minutes." in page and "Ends around 20:07" in page


def test_a_length_from_the_video_of_the_track(shelf, client, post, monkeypatch):
    from app_explorer.analytics.sets import _tracks

    rows = [("", "Side one", ""), ("A1", "So What", ""), ("A2", "All Blues", "11:33")]
    videos = [{"title": "Miles Davis - So What (Official Audio)", "duration": 560}]

    assert _tracks(rows, videos) == [
        {"position": "A1", "title": "So What", "seconds": 560, "is_estimate": True}, {"position": "A2", "title": "All Blues", "seconds": 693, "is_estimate": False},
    ]


@pytest.mark.parametrize(("key", "to", "order"), [(1, 2, [1002, 1003, 1001]), (3, 0, [1003, 1001, 1002]), (1, 99, [1002, 1003, 1001]), (1, -1, [1001, 1002, 1003])])
def test_a_track_moves_to_another_place(a_set, post, kept, key, to, order):
    post("/set/1/move", key=key, to=to)

    assert [track["id"] for track in kept()[0]["tracks"]] == order


def test_change_keeps_the_place_and_the_key(a_set, client, post, kept):
    window = client.get("/set_track?type=release&id=1002&set=1&instead_of=2").text
    assert "Change this track" in window and re.search(r'value="1" required checked', window)

    post("/set_track", type="release", id=1002, place=0, set=1, instead_of=2)

    assert [(track["key"], track["id"], track["title"]) for track in kept()[0]["tracks"]] == [(1, 1001, "Two"), (2, 1002, "One"), (3, 1003, "Two")]


def test_the_same_track_goes_in_a_set_once(a_set, post, kept):
    assert "in Evening of" in post("/set_track", type="release", id=1001, place=1, set=1).text
    assert len(kept()[0]["tracks"]) == 3
    # In another set it can be
    post("/set_track", type="release", id=1001, place=1, set="")
    assert [len(one["tracks"]) for one in kept()] == [3, 1]


def test_something_in_between_is_tied_to_both_sides(shelf, client, post, kept):
    post("/set_track", type="release", id=1001, place=1)
    post("/set_track", type="release", id=1003, place=1, set=1)
    # The bass player of every made-up record
    assert ties(client.get("/set/1").text) == ["Ann O&#39;Neil plays bass on both"]

    found = client.get("/set/1/between/2").text
    assert "Player 90 plays drums on both. Then: Player 91 plays drums on both." in found

    post("/set_track", type="release", id=1002, place=1, set=1, before=2)
    assert [track["id"] for track in kept()[0]["tracks"]] == [1001, 1002, 1003]


def test_someone_who_ties_all_three_is_named_once(records, client, post):
    records((1001, [501], [], [90]), (1002, [502], [], [90]), (1003, [503], [], [90]))
    for id_release in (1001, 1003):
        post("/set_track", type="release", id=id_release, place=1, set=1 if id_release == 1003 else "")

    found = client.get("/set/1/between/2").text

    assert "on all three." in found and "Then:" not in found


def test_a_second_set_of_a_day_has_a_name_of_its_own(client, shelf, post, kept):
    for _ in range(3):
        post("/sets")

    first, second, third = [one["name"] for one in kept()]
    assert (second, third) == (f"{first} (2)", f"{first} (3)")


def test_the_search_finds_tracks_and_records_of_yours(shelf, client):
    page = client.get("/set_find?q=two+1002&set=1").text
    assert re.findall(r"id=(\d+)&amp;set=1&amp;place=1", page) == ["1002"]
    assert "Record 1003" in client.get("/set_find?q=RECORD+1003").text
    assert "Nothing of yours has" in client.get("/set_find?q=nothing").text


def test_a_record_that_is_not_yours_asks_first_and_is_to_find(load, client, post, kept, query):
    load(14)
    # An album that is missing, with its details
    type_album, id_album = query("SELECT type, id_album FROM album_tracks LIMIT 1")[0]
    asked = {"type": type_album, "id": id_album, "place": 0}

    assert "You do not have this record" in post("/set_track", **asked).text
    post("/set_track", **asked, allow=1)

    assert kept()[0]["others"] is True
    assert "To find" in client.get("/set/1").text and "To find first" in client.get("/set/1/turntable").text


def test_a_set_is_there_after_a_load_also_when_a_record_has_left(a_set, load, client):
    load(1001, 1003)

    page = client.get("/set/1").text

    assert page.count('class="set-track"') == 3 and "Record 1002" in page
    assert page.count("To find: you do not have this record") == 1


def test_a_set_or_a_track_that_another_window_took_out_says_so(a_set, client, post):
    post("/set/1/take_out", key=2)

    answer = post("/set/1/take_out", key=2)
    assert (answer.status_code, answer.text) == (404, "This track is not in the set any more.")
    assert post("/set/1/delete").headers["HX-Redirect"] == "/sets"
    assert client.get("/set/1").status_code == 404


@pytest.mark.parametrize("content", ["a: b", "- {id: 1, tracks: [{type: x}]}", "- {id: 1}\n- {id: 1}", "{", "- {id: 1, tracks: 4}"])
def test_a_file_that_cannot_be_read_says_so_and_stays(shelf, client, post, app_dir, content):
    (app_dir / "sets.yml").write_text(content)

    assert client.get("/sets").status_code == 409
    assert "cannot be used, so nothing has changed" in post("/set_track", type="release", id=1001, place=1).text
    assert (app_dir / "sets.yml").read_text() == content
    # The other pages are there
    assert client.get("/collection_item/1001").status_code == 200


def test_a_file_that_cannot_be_written_says_so(a_set, post, monkeypatch):
    def fail(*_):
        raise OSError("No space")

    monkeypatch.setattr("app_explorer.choices.write_whole", fail)

    answer = post("/set/1/move", key=1, to=2)
    assert (answer.status_code, "cannot write sets.yml" in answer.text) == (500, True)


def test_a_time_without_quotes_in_the_file(shelf, client, app_dir):
    (app_dir / "sets.yml").write_text("- {id: 1, name: Mine, starts: 21:30, tracks: []}")

    assert 'value="21:30"' in client.get("/set/1").text


def test_nothing_changes_without_the_header_of_the_app(a_set, client):
    assert client.post("/set/1/delete").status_code == 403


def test_the_name_is_text_and_not_html(a_set, client, post):
    post("/set/1/about", name="<b>Mine</b>")

    assert all("<b>Mine</b>" not in client.get(address).text for address in ("/sets", "/set/1", "/set/1/turntable"))


def test_the_record_page_opens_the_window(shelf, client):
    assert 'data-set-window="/set_track?type=release&amp;id=1001"' in client.get("/collection_item/1001").text


def test_the_best_pressing_is_vinyl_with_every_length(load, client, monkeypatch):
    monkeypatch.setattr(fake_discogs, "MASTERS", {14: 900, 15: 900})
    monkeypatch.setattr(fake_discogs, "FORMATS", {14: [("CD", ["Album"], None)]})
    load(14, 15)

    assert re.findall(r"type=release&amp;id=(\d+)", client.get("/set_find?q=two").text) == ["15"]


@pytest.fixture
def tie():
    """What ties album 0, by artist 1, and album 1, by artist 2, when a shelf has this of them."""
    from app_explorer.analytics.sets import _Shelf

    def found(leaders=({1}, {2}), members=None, players=(set(), set()), people=(set(), set()), plays=None, shared=()):
        shelf = _Shelf.__new__(_Shelf)
        shelf.who = {1: "Ann", 2: "Ben", 3: "Cat", 4: "Dee"}
        shelf.leaders, shelf.players, shelf.people = ({0: one, 1: other} for one, other in (leaders, players, people))
        shelf.members, shelf.plays, shelf.on = members or {}, plays or {}, {1: 9, 2: 9, 3: 5, 4: 2}
        texts = "Both have the song “{}”", "Both recorded at {}", "Both on {}"
        shelf.shared = [({0: {7: name}, 1: {7: name}} if name else {}, text) for name, text in zip((*shared, None, None, None)[:3], texts, strict=True)]
        what = shelf.tie(0, 1)
        return what and what[1]

    return found


def test_each_kind_of_tie_has_its_sentence_and_the_closest_comes_first(tie):
    shared = {"shared": ("Summertime", "The Hall", "Blue Note")}
    people = shared | {"people": ({3}, {3})}
    players = people | {"players": ({3, 4}, {3, 4}), "plays": {(0, 4): {"Tenor Saxophone"}, (1, 4): {"Tenor Saxophone"}}}
    members = players | {"members": {1: {3}, 2: {3}}}

    assert tie() is None
    assert tie(shared=(None, None, "Blue Note")) == "Both on Blue Note"
    assert tie(shared=(None, "The Hall", "Blue Note")) == "Both recorded at The Hall"
    assert tie(**shared) == "Both have the song “Summertime”"
    assert tie(**people) == "Cat is on both"
    # Of two people the one on the fewest of your records
    assert tie(**players) == "Dee plays tenor saxophone on both"
    assert tie(**members) == "Cat has been in both"
    assert tie(**members | {"leaders": ({1}, {1, 2})}) == "Both by Ann"


def test_the_artist_of_one_of_the_two_comes_before_a_guest_of_both(tie):
    assert tie(players=({1, 4}, {1, 2, 4}), plays={(0, 1): {"Vocals"}, (1, 1): {"Vocals"}}) == "Ann sings on both"


@pytest.mark.parametrize(
    "name, words", [("Backing Vocals", "sings"), ("Choir", "sings"), ("Rap", "raps"), ("Whistling", "whistles"), ("Piano", "plays piano"), ("French Horn", "plays French horn")]
)
def test_a_voice_is_not_played(tie, name, words):
    assert tie(players=({3}, {3}), plays={(0, 3): {name}, (1, 3): {name}}) == f"Cat {words} on both"


def test_with_too_few_records_for_an_evening_the_tab_has_your_sets(shelf, client, monkeypatch):
    from app_explorer.analytics import Evening

    monkeypatch.setattr(Evening, "are_there", lambda self: False)

    page = client.get("/evening", follow_redirects=True)

    assert page.request.path == "/sets" and "An evening" in page.text
