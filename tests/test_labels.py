"""Tests for the page of a label, and for finding one."""

import re

import fake_discogs
import pytest

from db_operations import DBStorage

# id: by, the labels, and what others did on it. 42 and 43 are two pressings of one album
RECORDS = {
    31: (5, [(70, "Blue Tone (2)", "BT 1")], [(80, "Recorded By [At Home], Mastered By"), (81, "Photography By"), (82, "Bass")]),
    32: (5, [(70, "Blue Tone (2)", "BT 2"), (71, "Parent", "none")], [(80, "Engineer"), (81, "Design [Cover]"), (82, "Bass, Artwork")]),
    33: (2, [(70, "Blue Tone (2)", "none")], [(80, "Mixed By"), (5, "Design"), (82, "Artwork"), (83, "Liner Notes")]),
    34: (2, [(72, "Next Door", "ND 1")], []),
    35: (5, [(72, "Next Door", "ND 2")], []),
    36: (7, [(73, "Alone", "A 1")], [(80, "Engineer")]),
    37: (7, [(74, "Not On Label (Annie Self-released)", "none")], []),
    42: (7, [(75, "Twice", "T 1")], [(80, "Engineer")]),
    43: (7, [(75, "Twice", "T 2"), (75, "Twice", "T 2-A")], [(80, "Engineer")]),
}


@pytest.fixture
def shelf(load, client, monkeypatch):
    """Loads these records, and gives the page of a label."""
    people = {80: "Rudy", 81: "Francis", 82: "Percy", 83: "Nat"}
    monkeypatch.setattr(fake_discogs, "ARTISTS", fake_discogs.ARTISTS | {id_: (name, [], [], [], 0) for id_, name in people.items()})
    monkeypatch.setattr(
        fake_discogs, "RELEASES",
        {id_: (f"Record {id_}", [by], ["Jazz"], ["Hard Bop"], credits) for id_, (by, _, credits) in RECORDS.items()},
    )
    monkeypatch.setattr(fake_discogs, "LABELS", {id_: labels for id_, (_, labels, _) in RECORDS.items()})
    monkeypatch.setattr(fake_discogs, "MASTERS", {42: 900, 43: 900})
    load(*RECORDS)
    return lambda id_label: client.get(f"/label/{id_label}")


def _part(page: str, name: str) -> str:
    return page.partition(f'<section id="{name}"')[2].partition("</section>")[0]


def _text(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", html))


def test_the_page_says_what_you_have_of_the_label(shelf):
    page = shelf(70).text

    assert "<h1>Blue Tone</h1>" in page
    assert "You have 3 albums of it, by 2 artists, with music from 1990." in _text(page)
    albums = _part(page, "albums")
    assert re.findall(r'href="/collection_item/(\d+)"', albums) == ["31", "32", "33"]
    assert re.findall(r'<span class="label-catno">([^<]+)<', albums) == ["BT 1", "BT 2"]


def test_who_made_it_is_named_with_what_they_did(shelf):
    makers = _part(shelf(70).text, "makers")

    # Not Percy, who plays on 32 and so made the look of one only, nor Nat, who wrote the notes. Solo did
    # that of one album
    assert re.findall(r"(Rudy|Francis|Percy|Nat|Solo)", makers) == ["Rudy", "Francis"]
    assert "Rudy Recording, Mastering, Mixing · 3 albums" in _text(makers)
    assert "Photography, Design · 2 albums" in _text(makers)
    assert re.findall(r'href="(/person/[^"]+)"', makers) == ["/person/80", "/person/81"]


def test_who_made_it_leads_to_the_labels_they_worked_for(shelf, client):
    page = client.get("/person/80").text
    labels = _part(page, "labels")

    # 31, 32 and 33, with one album for each of the others. Twice has two pressings of it
    assert re.findall(r'href="/label/(\d+)">([^<]+?) <', labels) == [("70", "Blue Tone"), ("73", "Alone"), ("71", "Parent"), ("75", "Twice")]
    assert "Blue Tone 3 albums" in _text(labels) and "Twice 1 album" in _text(labels)
    assert client.get("/label/70").status_code == 200


def test_who_plays_on_several_albums_by_others_is_a_house_player(shelf):
    players = _part(shelf(70).text, "players")

    (percy,) = [one for one in players.split("<li>") if "Percy" in one]
    assert 'href="/person/82"' in percy
    assert re.findall(r'href="/collection_item/(\d+)"', percy) == ["31", "32"]
    # Those of the artist themselves do not count
    assert "Solo" not in players


def test_a_label_is_near_by_artists_with_other_albums_there(shelf):
    near = _part(shelf(70).text, "near")

    # Not the parent: it is on the same record, and that says nothing
    assert re.findall(r'href="/label/(\d+)">([^<]+)<', near) == [("72", "Next Door")]
    assert "2 artists on both: Solo, Other Band" in _text(near)
    assert 'id="near"' not in shelf(71).text


def test_two_pressings_of_an_album_count_once(shelf):
    page = shelf(75).text

    assert "You have 1 album of it, by 1 artist" in _text(page)
    assert re.findall(r'href="/collection_item/(\d+)"', _part(page, "albums")) == ["42"]


def test_a_label_with_one_album_has_only_that_album(shelf):
    page = shelf(73).text

    assert re.findall(r'<section id="(\w+)"', page) == ["albums", "missing"]
    assert 'href="https://www.discogs.com/label/73"' in page


@pytest.mark.parametrize("id_label", [74, 999])
def test_what_is_no_label_has_no_page(shelf, id_label):
    assert shelf(id_label).status_code == 404


def test_the_page_of_a_record_leads_to_its_labels(shelf, client):
    page = client.get("/collection_item/32").text
    assert '<a href="/label/70">Blue Tone</a> BT 2 · <a href="/label/71">Parent</a>' in page

    page = client.get("/collection_item/37").text
    assert "Not On Label" in page and 'href="/label/' not in page


def test_a_name_from_discogs_is_not_read_as_html(load, client, monkeypatch):
    monkeypatch.setattr(fake_discogs, "LABELS", {11: [(76, "<b>Bold</b> & Co", "<i>1")], 12: [(76, "<b>Bold</b> & Co", "2")]})
    load(11, 12)

    for address in ("/collection_item/11", "/label/76", "/home_search?q=bold"):
        page = client.get(address).text
        assert "&lt;b&gt;Bold&lt;/b&gt; &amp; Co" in page
        assert "<b>Bold" not in page and "<i>1" not in page


def test_the_most_common_way_to_write_a_label_is_its_name(load, client, monkeypatch):
    monkeypatch.setattr(fake_discogs, "LABELS", {11: [(76, "Dol", "1")], 12: [(76, "DOL", "2")], 13: [(76, "DOL", "3")]})
    load(11, 12, 13)

    assert "<h1>DOL</h1>" in client.get("/label/76").text


def test_the_search_finds_a_label(shelf, client):
    found = client.get("/home_search?q=blue").text.partition('id="found-labels"')[2]
    assert 'href="/label/70"' in found and "Blue Tone" in _text(found) and "3 albums" in _text(found)

    # Its number at Discogs is not shown, so it is not found by it either
    assert "found-labels" not in client.get("/home_search?q=(2)").text
    assert "found-labels" not in client.get("/home_search?q=not on").text


@pytest.mark.parametrize(("role", "work"), [
    ("Recorded By [Recording By], Mastered By", ("Recording", "Mastering")),
    ("Mastering Engineer", ("Mastering",)),
    ("Lacquer Cut By", ("Lacquer cut",)),
    ("Design [Cover], Photography By", ("Design", "Photography")),
    ("Artwork, Art Direction", ("Artwork", "Design")),
    ("Co-producer", ("Production",)),
    ("Executive-Producer", ()), ("Assistant Engineer", ()), ("Liner Notes", ()), ("Written-By", ()), ("Drums", ()),
    ("Product Manager", ()), ("Reissue Producer", ()), ("", ()), (None, ()),
])  # fmt: skip
def test_what_counts_as_the_sound_and_the_look(app_dir, role, work):
    from app_explorer.roles import made

    assert made(role) == work


@pytest.fixture
def origins(load, client, monkeypatch, app_dir, settings):
    """Loads an album by each artist on one label, with where they come from, and gives the part of its page about that.

    An artist is a name, the number and name of the place, and the country; None for what is not known.
    """
    def run(*artists, albums: int = 2, asked: bool = True, **changed) -> str:
        ids = range(200, 200 + len(artists))
        known = {id_: (name, [], [], [], 0) for id_, (name, *_) in zip(ids, artists, strict=True)}
        monkeypatch.setattr(fake_discogs, "ARTISTS", fake_discogs.ARTISTS | known)
        # One album is by all of them
        by = [list(ids)] if albums == 1 else [[ids[i % len(ids)]] for i in range(max(albums, len(ids)))]
        records = {500 + i: (f"Record {i}", some, ["Jazz"], ["Bop"], []) for i, some in enumerate(by)}
        records[499] = ("Hits", [194], ["Jazz"], ["Bop"], [])
        monkeypatch.setattr(fake_discogs, "RELEASES", records)
        monkeypatch.setattr(fake_discogs, "LABELS", {id_: [(70, "Blue Tone", "BT")] for id_ in records})
        load(*(id_ for id_ in records if id_ != 499 or albums > 1))
        for id_, (_, id_place, name, country) in zip(ids, artists, strict=True):
            if asked:
                values = [f"'{value}'" if value else "NULL" for value in ("born", id_place, name, country)]
                DBStorage(str(app_dir / "collection.db")).execute_sql(
                    f"INSERT INTO artist_place VALUES ({id_}, now(), {', '.join(values)}, {'1, 50' if id_place else 'NULL, NULL'})"
                )
        settings(**{"places": "wikidata"} | changed)
        return _part(client.get("/label/70").text, "origins")

    return run


ANN, BEN = ("Ann (2)", "Q84", "London", "GB"), ("Ben", "Q84", "London", "GB")


def test_a_label_says_where_its_artists_come_from(origins, client):
    part = origins(ANN, BEN, ("Cas", "Q60", "New York City", "US"), ("Dee", None, None, "FR"), ("Eva", None, None, None))

    # Those with the most first. France has no dot on the map, so no link
    assert re.findall(r'<a href="(/places[^"]+)">([^<]+)<', part) == [("/places?place=Q84", "London"), ("/places?place=Q60", "New York City")]
    assert re.findall(r"<span>([^<]+)</span>", part) == ["Ann, Ben", "Dee", "Cas"]
    assert "London , United Kingdom Ann, Ben France , no more is known Dee" in _text(part)
    # Nor is Various counted, who has an album on it too
    assert "Of 1 artist it is not known." in _text(part) and "elsewhere" not in part
    assert client.get("/places?place=Q84").status_code == 200


def test_eight_places_of_a_label_are_named_and_the_rest_counted(origins):
    part = origins(ANN, BEN, *((f"Artist {i}", f"Q{i}", f"Town {i}", "NL") for i in range(1, 10)))

    assert part.count("<li>") == 8 and part.index("London") < part.index("Town 1")
    assert "2 more artists are from elsewhere." in _text(part) and "not known" not in part


@pytest.mark.parametrize("without", [
    {"places": "off"},  # Turned off again, with the places of an earlier load still there
    {"asked": False},
])  # fmt: skip
def test_without_the_places_a_label_says_nothing_of_them(origins, without):
    assert origins(ANN, BEN, **without) == ""


def test_the_origins_need_something_to_say(origins):
    assert origins(ANN, ("Eva", None, None, None)) == ""


def test_a_label_with_one_album_has_no_origins(origins):
    assert origins(ANN, BEN, albums=1) == ""
