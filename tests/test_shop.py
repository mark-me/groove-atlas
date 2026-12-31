"""Tests for In the shop.

Artist 5, Solo, has release 14, a version of master 114, and misses the masters 201 and 202, and release 203.
"""

import re
import time
from concurrent.futures import ThreadPoolExecutor

import fake_discogs
import pytest
import yaml
from fake_discogs import _by_solo

from db_operations import DBStorage

HEADERS = {"X-Groove-Atlas": "1"}


@pytest.fixture
def press(client):
    """Presses a button of an album."""
    return lambda id_album, action="look_for", kind="master": client.post(f"/album/{kind}/{id_album}/{action}", headers=HEADERS).status_code


@pytest.fixture
def file(app_dir):
    return app_dir / "shopping.yml"


def text(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def answers(client, asked: str) -> list:
    """Of each album that is found: the answer, the title, and all that is said of it."""
    page = client.get("/in_the_shop_search", query_string={"q": asked}).text
    found = [one.partition("</li>")[0] for one in page.split("<li>")[1:]]
    return [(re.search(r'class="answer[^>]*>([^<]+)', one)[1], text(one.partition("<h3>")[2].partition("</h3>")[0]), text(one)) for one in found]


def said(client, asked: str) -> list:
    return [one[:2] for one in answers(client, asked)]


def listed(client, query: str = "") -> list:
    """The bins: what is on the card, and the titles with whether they have the button and the mark."""
    page = client.get(f"/in_the_shop?{query}").text.partition('id="to-look-for"')[2].partition("</main>")[0]
    return [
        (one.partition("<")[0], [
            (text(album.partition("<h4>")[2].partition("</h4>")[0]), "data-found" in album, "On your wantlist at Discogs" in album)
            for album in one.split("<li>")[1:]
        ])
        for one in page.split('<h3 class="bin">')[1:]
    ]


# Do I have it?


def test_what_you_have_is_first_and_then_what_you_miss_by_the_best_known(load, client):
    load(14)

    found = answers(client, "solo")

    assert [one[:2] for one in found] == [
        ("You have it", "Fourth"), ("You do not have it", "Well known"),
        ("You do not have it", "Little known"), ("You do not have it", "One version"),
    ]
    assert "Solo" in found[0][2] and "1990 · Netherlands · Vinyl" in found[0][2]
    assert "You have 1 album by them" in found[1][2]
    # Not what they are only a guest on, or did not release themselves
    assert "Bootleg" not in str(found) and "Hits of the year" not in str(found)


@pytest.mark.parametrize(
    ("asked", "title"),
    [("well", "Well known"), ("KNOWN solo well", "Well known"), ("  wéll ", "Well known"), ("one ver", "One version")],
)
def test_words_of_the_title_and_the_artist_in_any_order(load, client, asked, title):
    load(14)
    assert ("You do not have it", title) in said(client, asked)


def test_signs_and_accents_do_not_matter(load, client, monkeypatch):
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", [_by_solo(301, "Don't Stop!"), _by_solo(302, "J.J. & Björk"), _by_solo(303, "!!!")])
    load(14)
    for asked, title in (("dont stop", "Don't Stop!"), ("don’t", "Don't Stop!"), ("jj and bjork", "J.J. & Björk"), ("!!!", "!!!")):
        assert said(client, asked) == [("You do not have it", title.replace("'", "&#39;").replace("&", "&amp;") if "&" in title else title.replace("'", "&#39;"))], asked


def test_another_pressing_is_having_it_and_says_which(load, client, app_dir, monkeypatch):
    monkeypatch.setattr(fake_discogs, "MASTERS", fake_discogs.MASTERS | {12: 114})
    load(12, 14)
    DBStorage(str(app_dir / "collection.db")).execute_sql("UPDATE release SET year = 1971, country = 'Japan' WHERE id_release = 12")

    found = [one for one in answers(client, "fourth") if one[0] == "You have it"]

    assert len(found) == 1
    assert "1971 · Japan · Vinyl" in found[0][2] and "1990 · Netherlands · Vinyl" in found[0][2]


def test_one_by_the_same_name_does_not_say_that_you_do_not_have_it(load, client, monkeypatch):
    rows = [_by_solo(301, "Fourth", has=9000), _by_solo(302, "FOURTH!", has=8000), _by_solo(303, "Fourth of July", has=2)]
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", rows)
    load(14)

    assert said(client, "fourth") == [
        ("You have it", "Fourth"), ("You do not have it", "Fourth of July"),
        ("You have one by this name", "Fourth"), ("You have one by this name", "FOURTH!"),
    ]


def test_nothing_found_says_what_that_means(load, client):
    load(14)
    page = client.get("/in_the_shop?q=Nobody+at+all").text
    assert "Nothing found." in page and "It is not in your collection, and it is not by an artist of yours." in text(page)
    assert client.get("/in_the_shop_search?q=+").text == ""


def test_what_is_not_for_me_is_found_and_says_so(load, client, press):
    load(14)
    press(202, "hide")
    found = answers(client, "well known")
    assert found[0][:2] == ("You do not have it", "Well known") and "You chose Not for me for it" in found[0][2]
    assert "Look for it" not in found[0][2] and "Bring back" in found[0][2]


def test_at_most_two_reasons_with_the_wantlist_first(load, client, wants):
    wants((2021, 202))
    load(14)
    reasons = answers(client, "well known")[0][2]
    assert "On your wantlist" in reasons and "You have 1 album by them" in reasons


def test_the_page_says_from_which_day_it_is_and_works_without_a_script(load, client):
    load(14)
    page = client.get("/in_the_shop?q=well").text
    assert "As of your last load, on" in page
    assert 'action="/in_the_shop"' in page and 'value="well"' in page and "Well known" in page


def test_many_that_you_have_are_behind_a_line(load, client, monkeypatch):
    releases = {id_: (f"Album {id_}", [5], ["Jazz"], [], []) for id_ in range(400, 406)}
    monkeypatch.setattr(fake_discogs, "RELEASES", releases)
    load(*releases)
    page = client.get("/in_the_shop_search?q=solo").text
    assert "And 3 more that you have</summary>" in page and page.count("You have it") == 6


def test_a_new_load_is_searched(load, client):
    load(14)
    assert ("You have it", "Second") not in said(client, "second")
    load(12, 14)
    assert ("You have it", "Second") in said(client, "second")


def test_typing_on_makes_what_is_searched_only_once(load, client, app_dir, monkeypatch):
    from app_explorer.analytics import Shop

    load(14)
    made, everything = [], Shop.everything

    def slowly(self):
        made.append(self)
        time.sleep(.2)
        return everything(self)

    monkeypatch.setattr(Shop, "everything", slowly)
    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(lambda asked: Shop(str(app_dir / "collection.db")).find(asked)["qty_miss"], ["w", "we", "wel", "well"]))
    assert len(made) == 1 and found[-1] == 1


# To look for


def test_an_album_goes_on_the_list_and_off_it(load, client, press, file):
    load(14)
    assert "There is nothing on your list" in client.get("/in_the_shop").text

    assert press(202) == press(202) == press(203, kind="release") == 200

    assert yaml.safe_load(file.read_text()) == [
        {"type": "master", "id": 202, "title": "Well known", "by": "Solo"},
        {"type": "release", "id": 203, "title": "One version", "by": "Solo"},
    ]
    assert listed(client) == [("S", [("One version", True, False), ("Well known", True, False)])]
    # Its buttons say so, wherever it is
    for address in ("/discover?all=1", "/artist/5", "/album/master/202"):
        page = client.get(address).text
        buttons = re.findall(r'data-look-for="/album/master/202"[^>]*><b>([^<]+)', page)
        assert buttons and set(buttons) == {"On your list"}, address
        others = re.findall(r'data-look-for="/album/master/201"[^>]*><b>([^<]+)', page)
        assert set(others) <= {"Look for it"}

    assert press(202, "found") == 200
    assert listed(client) == [("S", [("One version", True, False)])]


def test_the_list_survives_a_load_and_is_without_what_you_have_by_then(load, client, app_dir, press, file):
    load(14)
    press(202)
    load(14)
    assert listed(client) == [("S", [("Well known", True, False)])]

    # Any version of it
    DBStorage(str(app_dir / "collection.db")).execute_sql("UPDATE collection_items SET id_master = 202")
    assert listed(client) == [] and "Well known" in file.read_text()


def test_the_wantlist_is_in_it_and_cannot_be_changed_there(load, client, press, wants):
    wants((2021, 202), (2022, 202), (9001, 0))
    load(14)
    press(201)

    # By someone else, whom the app does not know. Another version is the same album
    assert listed(client) == [("E", [("Wanted", False, True)]), ("S", [("Little known", True, False), ("Well known", False, True)])]
    assert listed(client, "mine=1") == [("S", [("Little known", True, False)])]
    assert listed(client, "mine=1&mine=") == listed(client)

    press(202)
    assert listed(client, "mine=1") == [("S", [("Little known", True, False), ("Well known", True, True)])]
    press(202, "found")
    assert ("Well known", False, True) in listed(client)[1][1]


def test_what_is_not_for_me_is_not_on_it(load, client, press, wants):
    wants((2021, 202))
    load(14)
    press(201)
    press(201, "hide")
    press(202, "hide")
    assert listed(client) == []


def test_a_wantlist_from_before_the_names_were_kept(load, client, app_dir, wants):
    wants((9001, 0))
    load(14)
    db = DBStorage(str(app_dir / "collection.db"))
    for column in ("name_artist", "year", "url_thumb"):
        db.execute_sql(f"ALTER TABLE wantlist DROP COLUMN {column}")
    assert listed(client) == [("Artist not known", [("Wanted", False, True)])]


@pytest.mark.parametrize(
    ("name", "is_group", "card"),
    [
        ("Tom Waits", False, "W"), ("The Beatles", True, "B"), ("The Jazz Orchestra", False, "J"), ("Miles Davis Quintet", True, "M"),
        ("Hank Williams Jr.", False, "W"), ("Prince", False, "P"), ("Émilie Ångström", False, "A"), ("Various", False, "Various"),
        ("10cc", True, "#"), ("!!!", True, "#"), ("The The", True, "T"), ("The", True, "T"), ("", False, "Artist not known"),
    ],
)
def test_the_bins(app_dir, name, is_group, card):
    from app_explorer.analytics.shop import folded, in_the_bins

    assert in_the_bins(name, is_group, folded([name])[name])[0] == card


def test_the_order_of_the_bins(load, client, wants, monkeypatch):
    names = ["Various", "Zed", "10cc", "Ann Able", None]
    rows = [fake_discogs._want(9000 + n, 0, f"By {name}", (name,) if name else ()) for n, name in enumerate(names)]
    monkeypatch.setattr(fake_discogs, "WANTS", rows)
    load(14)
    assert [card for card, _ in listed(client)] == ["#", "A", "Z", "Various", "Artist not known"]


@pytest.mark.parametrize("content", ["{", "- type: master\n", "word"])
def test_a_file_that_is_wrong_stays_as_it_is(load, client, press, file, content):
    load(14)
    file.write_text(content)
    page = client.get("/in_the_shop").text
    assert "<code>shopping.yml</code> cannot be used" in page
    assert client.get("/discover").status_code == 200
    answer = client.post("/album/master/202/look_for", headers=HEADERS)
    assert answer.status_code == 409 and "shopping.yml" in answer.json["problem"] and file.read_text() == content


def test_only_the_app_itself_changes_the_list(load, client, press, file):
    load(14)
    assert client.post("/album/master/202/look_for").status_code == 403
    assert press(999) == 404 and not file.exists()


def test_home_leads_to_it(load, client):
    load(14)
    assert '<a class="pill to-shop" href="/in_the_shop">' in client.get("/").text
