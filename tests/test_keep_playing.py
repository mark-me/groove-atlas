"""Tests for what the television goes on with: the videos of a record in their order, and the albums after it.

What the page does with it is in static/television.js, which needs a browser.
"""

import json
import re

import pytest

from db_operations import DBStorage


def video(title: str, id_: str = "abcdefghijk", url: str = "https://www.youtube.com/watch?v=%s") -> dict:
    return {"title": title, "url_video": url % id_ if "%s" in url else url}


def track(position: str, title: str) -> dict:
    return {"position": position, "title": title, "duration": ""}


@pytest.mark.parametrize(("url", "found"), [
    ("https://www.youtube.com/watch?v=abc-EFGH_12", "abc-EFGH_12"), ("http://m.youtube.com/watch?x=1&v=abcdefghijk", "abcdefghijk"),
    ("https://youtu.be/abcdefghijk?t=3", "abcdefghijk"), ("https://www.youtube.com/watch?v=short", None),
    ("https://vimeo.com/123", None), ("https://youtube.com.example.org/watch?v=abcdefghijk", None),
    ("javascript://youtube.com/?v=abcdefghijk", None), ("https://[youtube.com/", None), ("", None), (None, None),
])  # fmt: skip
def test_which_videos_the_television_can_play(app_dir, url, found):
    from app_explorer.analytics.turntable import youtube_id

    assert youtube_id(url) == found


def test_the_order_is_the_first_video_of_each_track_over_both_sides(app_dir):
    from app_explorer.analytics.turntable import sides, to_play

    tracks = [track("A1", "Start"), track("A2", "Middle"), track("B1", "End")]
    videos = [
        video("The End"), video("Interview"), video("Start elsewhere", url="https://vimeo.com/1"),
        video("Start"), video("Start (live)"),
    ]  # fmt: skip

    # Not the one that is elsewhere, nor the loose one
    assert [one["title"] for one in to_play(sides(tracks, videos))] == ["Start", "The End"]


def test_loose_videos_play_only_when_no_track_has_one(app_dir):
    from app_explorer.analytics.turntable import sides, to_play

    videos = [video("Interview"), video("Elsewhere", url="https://vimeo.com/1"), video("All of it")]

    assert [one["title"] for one in to_play(sides([track("A1", "Start")], videos))] == ["Interview", "All of it"]


@pytest.fixture
def close(load, app_dir):
    """Loads the records, and makes these the ones that are close to 11, with a video for those that say so."""

    def run(albums: dict) -> None:
        load(11, 12, 13, 14, 15, 16, 17)
        db = DBStorage(str(app_dir / "collection.db"))
        db.execute_sql("DELETE FROM album_close")
        db.execute_sql("DELETE FROM release_videos")
        db.execute_sql("INSERT INTO release_videos (id_release, url_video, title) VALUES (11, 'https://youtu.be/abcdefghijk', 'One')")
        for place, (id_, url) in enumerate(albums.items(), start=1):
            db.execute_sql(f"INSERT INTO album_close VALUES (11, {id_}, {place}, ['Someone {id_}'], [], [])")
            if url:
                db.execute_sql(f"INSERT INTO release_videos (id_release, url_video, title) VALUES ({id_}, '{url}', 'Two')")

    return run


def goes_on(page: str) -> list:
    found = re.search(r'<script type="application/json" id="goes-on">(.*?)</script>', page, re.S)
    return json.loads(found[1]) if found else []


YOUTUBE = "https://www.youtube.com/watch?v=abcdefghijk"


def test_it_goes_on_with_the_closest_that_have_a_video_and_says_why(close, client):
    close({14: YOUTUBE, 12: None, 13: "https://vimeo.com/1", 16: YOUTUBE, 15: YOUTUBE})

    page = client.get("/collection_item/11").text
    found = goes_on(page)

    assert [one["address"] for one in found] == ["/collection_item/14", "/collection_item/16", "/collection_item/15"]
    assert (found[0]["title"], found[0]["by"], found[0]["videos"]) == ("Fourth", "Solo", "/collection_item/14/videos")
    assert "Someone 14" in found[0]["why"]
    assert "And what is close to it" in page
    # The part Close to it goes on showing four
    part = page.partition('<section id="close"')[2].partition("</section>")[0]
    assert re.findall(r'href="/collection_item/(\d+)"', part) == ["14", "12", "13", "16"]


def test_at_most_eight_albums_follow(close, client, monkeypatch):
    from app_explorer.analytics import keep_playing

    monkeypatch.setattr(keep_playing, "QTY_ALBUMS", 2)
    close({14: YOUTUBE, 16: YOUTUBE, 15: YOUTUBE})

    assert len(goes_on(client.get("/collection_item/11").text)) == 2


def test_without_a_close_album_with_a_video_there_is_no_such_choice(close, client):
    close({12: None})

    page = client.get("/collection_item/11").text

    assert "This record" in page and "And what is close to it" not in page and goes_on(page) == []


def test_the_videos_of_a_record_as_the_television_asks_for_them(close, client):
    close({14: YOUTUBE})

    assert client.get("/collection_item/14/videos").json == [{"id": "abcdefghijk", "title": "Two", "url": YOUTUBE}]
    assert client.get("/collection_item/999/videos").json == []


def test_an_album_you_miss_plays_only_itself(load, client):
    load(14)

    page = client.get("/album/master/202").text

    assert "This record" in page or "data-video" not in page
    assert "And what is close to it" not in page


def test_a_title_cannot_end_the_script(close, client, app_dir):
    close({14: YOUTUBE})
    DBStorage(str(app_dir / "collection.db")).execute_sql("UPDATE collection_items SET title = '</script><i>x</i>' WHERE id_release = 14")

    page = client.get("/collection_item/11").text

    assert "<i>x</i>" not in page
    assert goes_on(page)[0]["title"] == "</script><i>x</i>"
