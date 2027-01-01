"""Tests for the page of a record: its people, its turntable, and the ways on."""

import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def sides(app_dir):
    from app_explorer.analytics import sides

    return sides


@pytest.fixture
def execute(app_dir):
    return lambda sql: DBStorage(str(app_dir / "collection.db")).execute_sql(sql)


def tracks(*positions: str, duration: str = "3:00") -> list:
    return [{"position": position, "title": f"Track {n}", "duration": duration} for n, position in enumerate(positions)]


def divided(found: dict) -> dict:
    return {side["name"]: [track["position"] for track in side["tracks"]] for side in found["sides"]}


def part(page: str, name: str) -> str:
    return page.partition(f'<section id="{name}"')[2].partition("</section>")[0]


def linked(text: str) -> list:
    return [int(id_) for id_ in re.findall(r'href="/collection_item/(\d+)"', text)]


# The turntable


@pytest.mark.parametrize(("positions", "expected"), [
    (["A1", "A2", "B1"], {"side A": ["A1", "A2"], "side B": ["B1"]}),
    (["A", "B"], {"side A": ["A"], "side B": ["B"]}),
    (["A1a", "A1b", "B-1"], {"side A": ["A1a", "A1b"], "side B": ["B-1"]}),
    (["A1", "B1", "C1", "D1"], {"side A": ["A1"], "side B": ["B1"], "side C": ["C1"], "side D": ["D1"]}),
    (["AA1", "A1"], {"side AA": ["AA1"], "side A": ["A1"]}),
    (["1", "2", "10"], {None: ["1", "2", "10"]}),
    (["1-1", "1-2", "2-1"], {"disc 1": ["1-1", "1-2"], "disc 2": ["2-1"]}),
    (["CD1-1", "CD2-1"], {"disc 1": ["CD1-1"], "disc 2": ["CD2-1"]}),
    (["A1", "Video 1", "B1"], {"side A": ["A1"], "side B": ["B1"], "the other tracks": ["Video 1"]}),
    (["", ""], {None: ["", ""]}),
    ([], {}),
])
def test_the_tracks_are_on_their_side(sides, positions, expected):
    assert divided(sides(tracks(*positions), [])) == expected


def test_a_name_of_a_part_is_with_the_tracks_that_follow_it(sides):
    first, second = sides(tracks("A1", "", "B1", "B2", ""), [])["sides"]

    assert [track["is_heading"] for track in first["tracks"]] == [False]
    assert [track["is_heading"] for track in second["tracks"]] == [True, False, False, True]
    assert ["ring" in track for track in second["tracks"]] == [False, True, True, False]


def test_a_longer_track_has_a_wider_ring_and_all_fit_on_the_record(sides):
    some = tracks("A1", "A2", "A3")
    some[1]["duration"], some[2]["duration"] = "1:02:00", "0:05"

    side = sides(some, [])["sides"][0]

    rings = [track["ring"] for track in side["tracks"]]
    assert (side["length"], side["has_lengths"]) == ("1:05:05", True)
    assert rings[1]["width"] > rings[0]["width"] > rings[2]["width"] > 5
    edges = [edge for ring in rings for edge in (ring["radius"] + ring["width"] / 2, ring["radius"] - ring["width"] / 2)]
    assert edges == sorted(edges, reverse=True) and edges[0] <= 232 and edges[-1] >= 90


@pytest.mark.parametrize("unknown", ["", None, "?"])
def test_without_the_length_of_every_track_the_rings_are_as_wide(sides, unknown):
    some = tracks("A1", "A2")
    some[1]["duration"] = unknown

    side = sides(some, [])["sides"][0]

    assert (side["length"], side["has_lengths"]) == (None, False)
    assert len({track["ring"]["width"] for track in side["tracks"]}) == 1


def test_a_side_with_more_than_twenty_tracks_has_no_rings(sides):
    assert [sides(tracks(*map(str, range(1, n + 1))), [])["sides"][0]["has_rings"] for n in (20, 21)] == [True, False]


def test_a_video_is_with_the_longest_title_in_its_own_and_none_gets_lost(sides):
    some = [{"position": f"A{n}", "title": title, "duration": ""} for n, title in enumerate(("Rain", "Don’t Stop the Rain", "Art", "?"), 1)]
    videos = [{"title": title, "url_video": str(n)} for n, title in enumerate(
        ("Band - DON'T STOP THE RAIN (live)", "Band - Rain", "Rain, again", "The party", "What?", None)
    )]

    found = sides(some, videos)

    assert [[video["url_video"] for video in track["videos"]] for track in found["sides"][0]["tracks"]] == [["1", "2"], ["0"], [], []]
    assert [video["url_video"] for video in found["videos"]] == ["3", "4", "5"]


# Sounds like it


def test_sounds_like_it_has_the_most_styles_in_common_first_then_the_closest_year(app_dir):
    from app_explorer.analytics import sounds_like

    def record(id_: int, styles: set, year: int | None, artist: int, has_page: bool = True) -> dict:
        return {"id_release": id_, "styles": styles, "year": year, "artists": [{"id_artist": artist, "has_page": has_page}]}

    records = {r["id_release"]: r for r in (
        record(1, {"Punk", "Indie"}, 1990, 1), record(2, {"Punk"}, 1991, 2), record(3, {"Punk"}, 1980, 3), record(4, {"Punk"}, None, 4),
        record(5, {"Punk", "Indie"}, 1950, 5), record(6, {"Punk", "Indie"}, 1990, 1), record(7, {"Dub"}, 1990, 7), record(8, set(), 1990, 8),
        record(9, {"Dub"}, 1990, 194, False), record(10, {"Dub"}, 1991, 194, False),
    )}

    assert [r["id_release"] for r in sounds_like(records, 1, 6)] == [5, 2, 3, 4]
    assert len(sounds_like(records, 1, 2)) == 2
    assert sounds_like(records, 8, 6) == sounds_like(records, 99, 6) == []
    # Two records by "Various" are not by the same artist
    assert [r["id_release"] for r in sounds_like(records, 9, 6)] == [7, 10]


# The page


def test_the_people_have_their_other_records_without_those_by_the_same_artist(load, client, execute):
    # 11 and 15 are both by artist 1
    load(11, 12, 13, 14, 15, 16, 17)
    for id_artist, on in {20: (11, 15), 21: (11, 12, 13, 14, 16, 17), 22: (11, 13)}.items():
        for id_release in on:
            execute(f"INSERT INTO release_credits (id_artist, name_artist, role, id_release) VALUES ({id_artist}, 'Player {id_artist}', 'Drums', {id_release})")

    people = part(client.get("/collection_item/11").text, "people").split("<li>")[1:]

    others = {re.search(r"<a [^>]*>([^<]+)</a>", one)[1]: one for one in people}
    assert len(linked(others["Player 21"])) == 4 and "+1<" in others["Player 21"]
    assert linked(others["Player 22"]) == [13]
    assert linked(others["Player 20"]) == []
    names = list(others)
    assert names.index("Player 21") < names.index("Player 22") < names.index("Player 20")


def test_the_page_leads_to_the_stations_and_back(load, client):
    load(11, 12)

    page = client.get("/collection_item/12").text
    assert 'href="/collection_items?genre=Rock">Rock<' in page and 'href="/collection_items?style=Punk">Punk<' in page
    assert "Back to" not in page
    assert "Back to Punk" in client.get("/collection_item/12?genre=Rock&style=Punk").text
    assert "Back to All Rock" in client.get("/collection_item/12?genre=Rock").text
    # Not one of its own
    assert "Back to" not in client.get("/collection_item/12?genre=Rock&style=Dub").text
    assert "Back to" not in client.get("/collection_item/12?genre=Jazz").text
    assert 'href="/collection_item/12?genre=Rock&amp;style=Punk"' in client.get("/collection_items?genre=Rock&style=Punk").text


def test_the_opener_says_what_is_known(load, client, execute):
    load(11, 12)

    page = client.get("/collection_item/12").text
    assert '1990 · Vinyl · <a href="/label/1">Label</a></p>' in page
    assert "In your collection since January 2020. 3 people have it, 2 want it." in page
    assert 'href="https://www.discogs.com/release/12"' in page

    execute("UPDATE release_labels SET catno = 'LB 12'")
    execute("UPDATE release_formats SET qty_format = '2'")
    execute("INSERT INTO collection_items BY NAME SELECT * REPLACE (id_instance + 1 AS id_instance, '2015-03-01' AS date_added) FROM collection_items WHERE id_release = 12")
    page = client.get("/collection_item/12").text
    assert '1990 · 2 × Vinyl · <a href="/label/1">Label</a> LB 12</p>' in page
    assert "In your collection since March 2015, 2 copies." in page


def test_every_video_is_on_the_page_once(load, client, execute):
    load(12)
    execute("INSERT INTO release_videos (id_release, url_video, title) VALUES (12, 'https://example.org/two', 'Second: Two')")

    page = part(client.get("/collection_item/12").text, "tracks")

    assert page.count('href="https://example.org/two"') == page.count('href="https://example.org/v"') == 1
    assert 'href="https://example.org/two"' in page.partition("<b>Two</b>")[2].partition("</li>")[0]
    assert 'href="https://example.org/v"' in page.partition("Other videos")[2]


@pytest.mark.parametrize("address", ["/collection_item/12", "/album/master/202"])
def test_nothing_is_asked_of_youtube_before_a_video_is_chosen(load, client, address):
    load(12, 14)

    answer = client.get(address)
    tracks = part(answer.text, "tracks")

    # The screen is empty, and the links work without the script
    assert '<div class="tv" role="group" aria-label="Television" hidden>' in tracks and '<div class="tv-screen"></div>' in tracks
    assert "<iframe" not in answer.text
    assert not re.search(r'(src|href)="[^"]*(youtube|ytimg)', answer.text)
    assert re.search(r'<a [^>]*href="https://example.org/[^"]+" target="_blank" rel="noopener"', tracks)


def test_youtube_hears_which_site_shows_the_player(load, client):
    load(12)

    # Without it the player refuses with error 153. The browser sends it unless the app says otherwise
    assert client.get("/collection_item/12").headers.get("Referrer-Policy") in (None, "strict-origin-when-cross-origin")
    script = client.get("/static/player.js").text
    assert "player.referrerPolicy = 'strict-origin-when-cross-origin'" in script


def test_the_television_is_outside_the_sides(load, client, execute):
    load(12)
    execute("UPDATE release_tracks SET position = 'B1' WHERE id_release = 12 AND title = 'Two'")

    tracks = part(client.get("/collection_item/12").text, "tracks")

    # In a side it would move when the record is turned, and the video would start again
    assert "Turn to side" in tracks
    assert tracks.index('class="tv"') < tracks.index('class="turntable-side"') and tracks.count('class="tv"') == 1


def test_a_record_without_a_video_has_no_television(load, client, execute):
    load(12)
    execute("DELETE FROM release_videos WHERE id_release = 12")

    tracks = part(client.get("/collection_item/12").text, "tracks")

    assert "turntable-record" in tracks and 'class="tv"' not in tracks


def test_you_miss_the_best_known_by_the_first_artist(load, client):
    load(14)

    missing = part(client.get("/collection_item/14").text, "missing")

    assert "You miss by Solo" in missing
    assert re.findall(r'<div><a [^>]*>([^<]+)<', missing)[0] == "Well known"
    assert len(re.findall("<li>", missing)) <= 3


def test_a_part_without_anything_is_left_out(load, client, execute):
    load(11, 17)
    # What can be missing at Discogs
    for table in ("release_tracks", "release_videos", "release_styles", "release_genres", "release_labels", "release_formats", "release_credits", "release_track_artists", "release_stats"):
        execute(f"DELETE FROM {table} WHERE id_release = 17")
    execute("UPDATE collection_items SET date_added = NULL WHERE id_release = 17")
    # That it is from the year of the music says nothing without its format: it can be a reissue of that year
    assert "the year the music came out" not in client.get("/collection_item/17").text
    execute("DELETE FROM release_companies WHERE id_release = 17")
    execute("UPDATE release SET country = NULL WHERE id_release = 17")

    answer = client.get("/collection_item/17")

    assert answer.status_code == 200
    assert "<section" not in answer.text and "Listen" not in answer.text and "None" not in answer.text
    assert "In your collection." in answer.text


def test_the_list_is_complete_without_the_picture(load, client):
    load(12)

    page = part(client.get("/collection_item/12").text, "tracks")

    assert re.findall(r'<button type="button" data-track="(\d)"[^>]*aria-pressed="(\w+)"', page) == [("0", "true"), ("1", "false")]
    assert '<svg class="turntable-record" viewBox="0 0 580 500" aria-hidden="true">' in page
    assert "the rings are equally wide" in page
    # One side: nothing to turn
    assert "Turn to" not in page
