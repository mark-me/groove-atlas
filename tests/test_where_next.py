"""Tests for Where next?: who deserves a second record, and the styles that the collection hardly has."""

import re

import fake_discogs
import pytest

CHANGE = {"X-Groove-Atlas": "1"}


@pytest.fixture
def shelf(load, monkeypatch):
    """Loads a collection, with what is missing of its artists.

    `have` has per release the artist, its title and its styles; its album has 100 people. `missing` has per master the
    artist and how many people have it, and in `about` what else is known of it: its `title`, `styles`, number of
    `tracks`, and who is `on` it.
    """

    def run(have: dict, missing: dict, **more) -> None:
        about = {id_: rest for id_, (_, _, rest) in missing.items()}
        known = fake_discogs.ARTISTS | {id_: (f"Artist {id_}", [], [], [], 1) for id_ in {by for by, *_ in (*have.values(), *missing.values())}}
        everyone = known | more.get("artists", {})
        lists = {id_: [] for id_ in everyone}
        for id_, (by, title, _) in have.items():
            lists[by].append(fake_discogs._by_solo(100 + id_, title, has=100))
        for id_, (by, qty, rest) in missing.items():
            lists[by].append(fake_discogs._by_solo(id_, rest.get("title", f"Album {id_}"), has=qty))

        def album(id_master: int) -> dict:
            of = about.get(id_master, {})
            tracks = [{"position": f"A{n}", "type_": "track", "title": f"Track {n}", "duration": ""} for n in range(of.get("tracks", 8))]
            tracks[0]["extraartists"] = [fake_discogs._artist_ref(i, role="Guitar") for i in of.get("on", ())]
            return {"id": id_master, "title": "", "genres": ["Rock"], "styles": of.get("styles", ["Punk"]), "tracklist": tracks}

        monkeypatch.setattr(fake_discogs, "ARTISTS", everyone)
        monkeypatch.setattr(fake_discogs, "RELEASES", {
            id_: (title, [by], ["Rock"], styles, [(i, "Drums") for i in more.get("drums", {}).get(id_, ())]) for id_, (by, title, styles) in have.items()
        })  # fmt: skip
        monkeypatch.setattr(fake_discogs, "LISTS", lists)
        monkeypatch.setattr(fake_discogs, "_album", album)
        load(*have)

    return run


def second(page: str) -> dict:
    """Who deserves a second record, in order, with the album and the reasons."""
    part = re.search(r'<section id="second".*?</section>', page, re.S)
    found = {}
    for one in part[0].split('<li class="second-one">')[1:] if part else []:
        name = re.search(r"<h3><a[^>]*>([^<]+)</a>", one)[1]
        title = re.search(r'second-title"><a[^>]*>([^<]+)</a>', one)[1]
        why = re.search(r'second-why">(.*?)</ul>', one, re.S)[1]
        found[name] = title, [" ".join(re.sub(r"<[^>]+>", "", reason).split()) for reason in re.findall(r"<li>(.*?)</li>", why, re.S)]
    return found


def spots(page: str) -> dict:
    """The white spots, in order, with what is close and the albums to begin with."""
    part = re.search(r'<section id="spots".*?</section>', page, re.S)
    found = {}
    for one in re.split(r"<h3>", part[0])[1:] if part else []:
        name = re.sub(r"<[^>]+>", "", one.partition("</h3>")[0])
        near = re.sub(r"<[^>]+>", "", re.search(r"<p>Close to (.*?)</p>", one, re.S)[1])
        found[name] = near, re.findall(r'<li class="is-missed"><a[^>]*><img[^>]*/>([^<]+)</a>', one)
    return found


def test_only_who_has_one_album_and_the_best_known_of_what_is_missing(shelf, client):
    shelf(
        {20: (20, "First", ["Punk"]), 21: (21, "Second", ["Punk"]), 22: (21, "Third", ["Punk"]), 23: (23, "Fourth", ["Punk"])},
        {901: (20, 500, {}), 902: (20, 900, {}), 903: (21, 999, {}), 904: (23, 50, {})},
    )
    page = client.get("/where_next").text

    # Artist 21 has two, and nothing speaks for the album of artist 23: fewer people have it than the one that is there
    assert second(page) == {"Artist 20": ("Album 902", ["900 people have it, and 100 have yours"])}
    assert "You have one album by 2 artists." in page


def test_a_single_and_a_best_of_are_no_second_album(shelf, client):
    shelf({20: (20, "First", ["Punk"])}, {
        901: (20, 900, {"tracks": 4}), 902: (20, 800, {"title": "The Very Best Of"}), 903: (20, 700, {"title": "Greatest Hits"}),
        904: (20, 600, {"title": "Whits"}), 905: (20, 500, {}),
    })  # fmt: skip

    assert second(client.get("/where_next").text)["Artist 20"][0] == "Whits"


def test_what_is_on_the_wantlist_goes_first_whatever_it_is(shelf, wants, client):
    wants((7001, 902))
    shelf({20: (20, "First", ["Punk"])}, {901: (20, 900, {}), 902: (20, 50, {"tracks": 2})})

    assert second(client.get("/where_next").text) == {"Artist 20": ("Album 902", ["On your wantlist"])}


def test_the_most_reasons_go_first(shelf, client):
    shelf(
        {
            20: (20, "First", ["Punk"]), 21: (21, "The Best Of 21", ["Punk"]), 22: (22, "Third", ["Punk"]),
            23: (23, "Fourth", ["Punk"]), 24: (23, "Fifth", ["Punk"]),
        },
        {901: (20, 9000, {}), 902: (21, 300, {"on": [3]}), 903: (22, 200, {"on": [3]})},
        # Ann O'Neil plays on two records by another
        drums={23: [3], 24: [3]},
    )  # fmt: skip

    assert second(client.get("/where_next").text) == {
        "Artist 21": ("Album 902", ["Yours is a collection of their songs", "You know Ann O&#39;Neil on it", "300 people have it, and 100 have yours"]),
        "Artist 22": ("Album 903", ["You know Ann O&#39;Neil on it", "200 people have it, and 100 have yours"]),
        "Artist 20": ("Album 901", ["9,000 people have it, and 100 have yours"]),
    }


def test_stars_you_gave_are_a_reason(shelf, client, monkeypatch):
    item = fake_discogs._collection_item
    monkeypatch.setattr(fake_discogs, "_collection_item", lambda id_: item(id_) | {"rating": {20: 5, 21: 3}[id_]})
    shelf({20: (20, "First", ["Punk"]), 21: (21, "Second", ["Punk"])}, {901: (20, 50, {}), 902: (21, 50, {})})

    assert second(client.get("/where_next").text) == {"Artist 20": ("Album 901", ["You gave yours 5 stars"])}


def test_names_of_one_artist_count_together(shelf, client):
    # The Artist 20 Band is named after its member, so there are two albums by Artist 20
    shelf(
        {20: (20, "First", ["Punk"]), 21: (21, "Second", ["Punk"])}, {901: (20, 900, {}), 902: (21, 900, {})},
        artists={20: ("Artist Twenty", [], [21], [], 1), 21: ("The Artist Twenty Band", [20], [], [], 1)},
    )  # fmt: skip

    assert second(client.get("/where_next").text) == {}


def test_not_for_me_gives_the_next_one(shelf, client):
    shelf({20: (20, "First", ["Punk"])}, {901: (20, 900, {}), 902: (20, 800, {})})
    client.get("/where_next")

    assert client.post("/album/master/901/hide", headers=CHANGE).status_code < 300

    assert second(client.get("/where_next").text)["Artist 20"][0] == "Album 902"


def test_the_first_ten_are_shown_and_the_others_open(shelf, client):
    shelf({id_: (id_, "First", ["Punk"]) for id_ in range(20, 33)}, {900 + id_: (id_, 1000 - id_, {}) for id_ in range(20, 33)})
    page = client.get("/where_next").text

    assert len(second(page)) == 13
    assert len(second(page.partition('<details id="second-more"')[0] + "</section>")) == 10


def many(style: str, qty: int = 6, first: int = 20) -> dict:
    """So many albums of a style, by one artist."""
    return {id_: (20, f"Record {id_}", [style]) for id_ in range(first, first + qty)}


def test_a_style_that_is_hardly_there_next_to_what_there_is_a_lot_of(shelf, client):
    shelf(many("Hard Bop") | {40: (20, "Alone", ["Dub"])}, {
        901: (20, 300, {"styles": ["Hard Bop", "Free Jazz"]}), 902: (20, 900, {"styles": ["Hard Bop", "Free Jazz"]}), 903: (20, 100, {"styles": ["Free Jazz"]}),
        # Reggae is close to Dub, but there is not a lot of it
        904: (20, 100, {"styles": ["Dub", "Reggae"]}), 905: (20, 100, {"styles": ["Dub", "Reggae"]}),
        # One album of a style that is missed is too little to go by
        906: (20, 100, {"styles": ["Hard Bop", "Modal"]}),
    })  # fmt: skip
    page = client.get("/where_next").text

    assert spots(page) == {"Free Jazz": ("Hard Bop (6)", ["Album 902", "Album 901", "Album 903"])}
    assert "On no album of yours" in page


def test_a_style_on_three_albums_is_no_white_spot(shelf, client):
    missing = {901: (20, 300, {"styles": ["Hard Bop", "Free Jazz"]}), 902: (20, 900, {"styles": ["Hard Bop", "Free Jazz"]})}

    shelf(many("Hard Bop") | many("Free Jazz", 2, first=40), missing)
    assert list(spots(client.get("/where_next").text)) == ["Free Jazz"]

    shelf(many("Hard Bop") | many("Free Jazz", 3, first=40), missing)
    assert spots(client.get("/where_next").text) == {}


def test_what_says_nothing_of_the_sound_is_no_spot_and_not_close(shelf, client):
    shelf(many("Soundtrack") | many("Hard Bop", first=40), {
        901: (20, 300, {"styles": ["Hard Bop", "Interview"]}), 902: (20, 900, {"styles": ["Hard Bop", "Interview"]}),
        903: (20, 300, {"styles": ["Soundtrack", "Exotica"]}), 904: (20, 900, {"styles": ["Soundtrack", "Exotica"]}),
    })  # fmt: skip

    assert spots(client.get("/where_next").text) == {}


def test_an_album_is_in_one_spot_and_one_artist_does_not_fill_it(shelf, client):
    shelf(many("Hard Bop") | {40: (21, "Other", ["Punk"])}, {
        901: (20, 900, {"styles": ["Hard Bop", "Free Jazz"]}), 902: (20, 800, {"styles": ["Hard Bop", "Free Jazz"]}),
        903: (20, 700, {"styles": ["Hard Bop", "Free Jazz", "Space-Age"]}), 904: (21, 100, {"styles": ["Hard Bop", "Free Jazz", "Space-Age"]}),
    })  # fmt: skip

    assert spots(client.get("/where_next").text) == {
        "Free Jazz": ("Hard Bop (6)", ["Album 901", "Album 904", "Album 902"]), "Space-Age": ("Hard Bop (6)", ["Album 903"]),
    }  # fmt: skip


def test_without_anything_to_point_to_the_page_says_why(load, client):
    load(11)
    page = client.get("/where_next").text

    assert "There is nothing to point to yet" in page
    assert 'id="second"' not in page and 'id="spots"' not in page


def test_a_database_from_before_the_details_has_nothing_to_point_to(load, client, app_dir):
    from db_operations import DBStorage

    load(11, 12, 14)
    for table in ("album", "album_styles", "album_tracks", "album_track_artists"):
        DBStorage(str(app_dir / "collection.db")).drop_table(table)

    assert "There is nothing to point to yet" in client.get("/where_next").text


def on_map(page: str) -> dict:
    """The white spots on the map of styles, by name with where they are."""
    return {
        name: (float(x), float(y))
        for name, x, y in re.findall(r'aria-label="([^"]+), a white spot, close to.*?<circle cx="([\d.-]+)" cy="([\d.-]+)"', page, re.S)
    }


@pytest.fixture
def styles(shelf):
    """Four styles there are a lot of, so there is a map, and two white spots next to the same one."""
    lots = {id_: record for n, style in enumerate(("Hard Bop", "Modal", "Punk", "Ska")) for id_, record in many(style, first=20 + 10 * n).items()}
    shelf(lots, {
        901: (20, 900, {"styles": ["Hard Bop", "Free Jazz"]}), 902: (20, 800, {"styles": ["Hard Bop", "Free Jazz"]}),
        903: (20, 700, {"styles": ["Hard Bop", "Space-Age"]}), 904: (20, 600, {"styles": ["Hard Bop", "Space-Age"]}),
    })  # fmt: skip


def test_the_white_spots_are_on_the_map_and_no_name_is_over_another(styles, client):
    page = client.get("/styles").text
    found = on_map(page)
    places = [*found.values(), *((float(x), float(y)) for x, y in re.findall(r'id="style-.*?<circle cx="([\d.-]+)" cy="([\d.-]+)"', page, re.S))]

    assert list(found) == ["Free Jazz", "Space-Age"]
    assert len(places) == 6
    assert all(abs(x - u) >= 103.8 or abs(y - v) >= 25.8 for n, (x, y) in enumerate(places) for u, v in places[:n])
    assert page.count('class="to-spot"') == 2


def test_choosing_a_white_spot_shows_what_to_begin_with(styles, client):
    page = client.get("/styles?style=Free+Jazz").text

    assert "is not on the map" not in page
    assert re.search(r'<h2 id="chosen"[^>]*>Free Jazz</h2>', page)
    assert "Album 901" in page and "Album 903" not in page
    # The style it is close to lights up, and no other
    assert re.findall(r'aria-label="([^",]+), [^"]*" class="is-lit', page) == ["Hard Bop"]


def test_a_white_spot_leads_to_the_map_only_when_there_is_one(styles, shelf, client):
    assert "/styles?style=Free+Jazz" in client.get("/where_next").text

    shelf(many("Hard Bop"), {901: (20, 900, {"styles": ["Hard Bop", "Free Jazz"]}), 902: (20, 800, {"styles": ["Hard Bop", "Free Jazz"]})})
    page = client.get("/where_next").text
    assert list(spots(page)) == ["Free Jazz"]
    assert "See it on the map" not in page
