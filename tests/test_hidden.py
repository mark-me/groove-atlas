"""Tests for "Not for me". Artist 5 misses the masters 201 and 202, and release 203."""

import re
from concurrent.futures import ThreadPoolExecutor

import fake_discogs
import pytest
import yaml

from db_operations import DBStorage, close_database

HEADERS = {"X-Groove-Atlas": "1"}


@pytest.fixture
def choose(client):
    """Presses a button: hides an album, or brings it back."""

    def run(id_album: int, action: str = "hide", kind: str = "master") -> int:
        return client.post(f"/album/{kind}/{id_album}/{action}", headers=HEADERS).status_code

    return run


@pytest.fixture
def file(app_dir):
    return app_dir / "hidden.yml"


def part(page: str, id_: str) -> str:
    return page.partition(f'id="{id_}"')[2]


def offered(page: str) -> set:
    """What can be hidden on a page: all that is missing there."""
    return {int(id_) for id_ in re.findall(r'data-hide="/album/\w+/(\d+)"', page)}


def test_what_is_hidden_is_gone_from_every_place(load, client, choose, web, monkeypatch):
    load(14)
    monkeypatch.setattr(web, "QTY_MISSING", 10)
    places = {
        "list": lambda: part(client.get("/discover?all=1").text, "missed").partition("<details")[0],
        "covers": lambda: part(client.get("/discover?all=1").text, "covers").partition("</ul>")[0],
        "radar": lambda: part(client.get("/discover?all=1").text, "radar").partition('<div class="radar-text">')[0],
        "stack": lambda: part(client.get("/discover?all=1").text, "radar").partition("</section>")[0],
        "artist": lambda: part(client.get("/artist/5").text, "work"),
        "record": lambda: part(client.get("/collection_item/14").text, "missing"),
        "first page": lambda: client.get("/").text,
    }
    for name in ("list", "covers", "radar", "stack", "artist", "record"):
        assert "Well known" in places[name](), name

    for id_album in (202, 201):
        assert choose(id_album) == 200

    for name, place in places.items():
        assert "Well known" not in place() and "Little known" not in place(), name
        assert "One version" in place(), name
    assert offered(client.get("/discover").text) == offered(client.get("/artist/5").text) == {203}


def test_the_album_of_today_makes_room_and_comes_back(load, client, choose):
    load(14)

    def today() -> tuple:
        first_page = part(client.get("/").text, "today").partition("Worth finding")[2]
        return part(client.get("/discover").text, "today").partition("data-worth=\"")[2].partition('"')[0], first_page.partition("</h3>")[0]

    before = today()
    kind, id_album = before[0].split("-")

    choose(int(id_album), kind=kind)

    assert today()[0] != before[0] and today()[1] != before[1]
    # What it was can still be asked for, as Undo does
    assert f'data-worth="{before[0]}"' not in client.get(f"/discover?worth={before[0]}").text
    choose(int(id_album), "bring_back", kind=kind)
    assert today() == before and f'data-worth="{before[0]}"' in client.get(f"/discover?worth={before[0]}").text


def test_a_guest_role_on_it_is_hidden_too(load, client, choose):
    load(14)
    assert "Hits of the year" in client.get("/artist/5").text

    choose(206)

    assert "Hits of the year" not in client.get("/artist/5").text


def test_an_album_can_be_brought_back_to_its_place(load, client, choose):
    load(14)
    before = [client.get(address).text for address in ("/discover", "/artist/5")]
    choose(202)
    choose(203, kind="release")

    listed = part(client.get("/discover").text, "hidden")
    assert "Not for me for 2</summary>" in listed
    # The last one first, with who it is by and where it opens
    assert re.findall(r'data-bring-back="([^"]+)"', listed) == ["/album/release/203", "/album/master/202"]
    assert '<a href="/album/master/202">Well known</a> <span class="text-body-secondary">by Solo</span>' in listed

    assert choose(202, "bring_back") == choose(203, "bring_back", kind="release") == 200
    assert [client.get(address).text for address in ("/discover", "/artist/5")] == before


def test_the_next_best_known_takes_its_place(load, client, choose, monkeypatch):
    rows = [fake_discogs._by_solo(300 + n, f"Album {n}", has=1000 - n) for n in range(5)]
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", rows)
    load(14)
    assert offered(client.get("/discover").text) == {300, 301, 302}

    choose(301)

    assert offered(client.get("/discover").text) == {300, 302, 303}


def test_a_load_does_not_ask_for_the_details_of_what_is_hidden(load, choose, app_dir):
    load(14)
    choose(202)
    DBStorage(str(app_dir / "collection.db")).execute_sql("DELETE FROM album")
    # The load copies the file, which has to have all of it
    close_database(str(app_dir / "collection.db"))
    asked = []

    load(14, before=asked.append)

    assert [url.rpartition("/")[2] for url in asked if "/masters/" in url] == ["201"]


def test_it_stays_hidden_after_a_load(load, client, choose):
    load(14)
    choose(202)

    load(14)

    assert 202 not in offered(client.get("/discover").text)
    assert "Not for me for 1</summary>" in client.get("/discover").text


def test_the_numbers_of_an_artist_agree_with_the_lists(load, client, choose):
    load(14)
    choose(202)

    page = client.get("/artist/5").text

    assert re.findall(r'<a id="work-(?:all|have|miss)"[^>]*>([^<]+)</a>', page) == ["All 3", "You have 1", "You miss 2"]
    assert "2 you miss</a>" in page and "Without 1 that you chose" in page
    assert len(offered(page)) == 2
    choose(201), choose(203, kind="release")
    page = client.get("/artist/5").text
    assert "you miss</a>" not in page and "Without 3 that you chose" in page and "There is nothing left that you miss" in client.get("/discover").text


def test_the_page_of_a_hidden_album_is_there_to_bring_it_back(load, client, choose):
    load(14)
    choose(202)

    page = client.get("/album/master/202").text

    assert "<h1>Well known</h1>" in page and 'data-bring-back="/album/master/202"' in page
    assert offered(page) == set()
    choose(202, "bring_back")
    assert offered(client.get("/album/master/202").text) == {202}


def test_one_that_you_buy_is_in_the_collection_as_any_other(load, client, choose, app_dir, monkeypatch):
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", [fake_discogs._by_solo(112, "Second", has=10)])
    load(14)
    choose(112)

    DBStorage(str(app_dir / "collection.db")).execute_sql("UPDATE collection_items SET id_master = 112")

    assert client.get("/album/master/112").location == "/collection_item/14"
    assert 'id="hidden"' not in client.get("/discover").text
    page = client.get("/artist/5").text
    assert "that you chose" not in page and 'href="/collection_item/14"' in part(page, "work")


def test_the_file_says_what_is_in_it(load, choose, file):
    load(14)
    choose(202)
    choose(202)
    choose(203, kind="release")

    assert yaml.safe_load(file.read_text()) == [
        {"type": "master", "id": 202, "title": "Well known", "by": "Solo"},
        {"type": "release", "id": 203, "title": "One version", "by": "Solo"},
    ]
    assert len([line for line in file.read_text().splitlines() if not line.startswith("#")]) == 2


def test_a_file_with_only_the_type_and_the_id_is_enough(load, client, choose, file):
    load(14)
    file.write_text("- {type: master, id: 202}\n")

    assert 202 not in offered(client.get("/discover").text)
    assert choose(202, "bring_back") == 200 and 202 in offered(client.get("/discover").text)


@pytest.mark.parametrize(("content", "said"), [
    ("- {type: master, id: 202", "Line 2 is not YAML"),
    ("type: master\nid: 202", "has to be a list"),
    ("- {type: label, id: 202}", "Album 1 in the list"),
    ("- {type: master, id: 202}\n- {type: master, id: '201); DROP'}", "Album 2 in the list"),
    ("- {type: master, id: true}", "Album 1 in the list"),
    ("- 202", "Album 1 in the list"),
])
def test_a_file_that_is_wrong_hides_nothing_and_stays_as_it_is(load, client, choose, file, content, said):
    load(14)
    file.write_text(content)

    page = client.get("/discover").text

    assert said in page and "cannot be used" in page
    assert offered(page) == {201, 202, 203}
    assert client.get("/artist/5").status_code == client.get("/album/master/202").status_code == 200
    assert choose(201) == choose(202, "bring_back") == 409
    assert file.read_text() == content


def test_a_file_that_cannot_be_written_changes_nothing(load, client, file, monkeypatch):
    from app_explorer import choices

    def full(*args):
        raise OSError(28, "No space left on device")

    load(14)
    monkeypatch.setattr(choices, "write_whole", full)

    answer = client.post("/album/master/202/hide", headers=HEADERS)

    assert answer.status_code == 500 and "cannot write" in answer.json["problem"]
    assert 202 in offered(client.get("/discover").text) and not file.exists()


def test_two_at_once_are_both_hidden(load, choose, app_dir, file):
    from app_explorer.hidden import hide

    load(14)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda n: hide(str(app_dir / "collection.db"), {"type": "master", "id": n, "title": "T", "by": "B"}), range(40)))

    assert {one["id"] for one in yaml.safe_load(file.read_text())} == set(range(40))


def test_only_the_app_itself_can_hide_and_only_what_is_in_a_list(load, client, choose, file):
    load(14)

    assert client.post("/album/master/202/hide").status_code == 403
    assert client.get("/album/master/202/hide").status_code == 405
    assert choose(999) == 404
    assert choose(202, "burn") == 404
    assert not file.exists()
