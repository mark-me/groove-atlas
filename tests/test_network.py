"""Tests for the network of artists: how a load derives it, and the pages that show it."""

import html
import re

import fake_discogs
import pytest

EVERYTHING = (11, 12, 13, 14, 15, 16)


def in_list(page: str) -> dict:
    """Who is in the list next to the picture, each with the kinds of tie and the records."""
    found = {}
    for item in re.findall(r'<li>\s*<img [^>]*>\s*<div>(.*?)</div>\s*</li>', page.partition('class="net-panel"')[2], re.S):
        ((id_artist, name),) = re.findall(r'<a href="/connections\?(?:ties=[^&"]*&amp;)?artist=(\d+)[^"]*"[^>]*>([^<]+)</a>', item)
        kinds = re.findall(r'</svg>([^<]+)</span>', item)
        found[int(id_artist)] = (html.unescape(name), kinds, [int(id_) for id_ in re.findall(r"/collection_item/(\d+)", item)])
    return found


def in_picture(page: str, kind: str = "wide", part: str = "net-planet") -> list:
    """Who is on the ring of the picture, or behind it with `net-planet is-next`."""
    picture = page.partition(f'class="net-picture is-{kind}"')[2].partition("</nav>")[0]
    return [int(id_) for id_ in re.findall(rf'<a class="{part}(?: is-right)?" [^>]*?artist=(\d+)', picture)]


def on_the_way(page: str) -> list:
    way = page.partition('class="net-way"')[2].partition("</ol>")[0]
    return [int(id_) for id_ in re.findall(r'class="net-stop"><a href="[^"]*?artist=(\d+)', way)]


def ties(query):
    rows = query("SELECT DISTINCT id_artist_from, id_artist_to, relation_type FROM artist_edge")
    return set(rows)


@pytest.mark.parametrize(
    ("role", "parts"),
    [
        ("Piano [Grand, Steinway], Liner Notes", ["Piano"]),
        ("Written-By", []),
        ("Recorded By, Mixed By", []),
        # In the making of the vinyl, not on the record
        ("Plated By", []),
        # They arrange the work, not the music
        ("Product Manager, Production Manager [Packaging]", []),
        ("Tour Manager, Make-Up, Stylist, Contractor, Piano", ["Piano"]),
        ("Arranged By, Producer", ["Arranged By", "Producer"]),
        ("Executive-Producer", []),
        ("", []),
        (None, []),
    ],
)
def test_only_some_roles_put_someone_on_the_record(app_dir, role, parts):
    from app_explorer.roles import on_the_record

    assert list(on_the_record(role)) == parts


def test_a_producer_does_not_play(app_dir):
    from app_explorer.roles import plays

    assert plays("Producer, Vocals")
    assert not plays("Producer")


def test_a_load_ties_the_artists(load, query):
    load(*EVERYTHING)

    assert ties(query) == {
        (1, 3, "member"),
        (1, 4, "member"),
        (2, 3, "member"),
        (3, 7, "name"),
        (3, 4, "together"),
        # Ann plays bass on every record; on those of her own bands and names she just belongs
        (3, 5, "credit"),
    }
    assert ("Ann O'Neil: Bass",) in query("SELECT detail FROM artist_edge WHERE relation_type = 'credit'")


def test_someone_outside_the_collection_ties_two_bands(load, query):
    load(11, 12)

    outside = query("SELECT id_artist FROM artist_vertex WHERE in_collection = 0")
    assert outside == [(3,)]
    assert {pair[:2] for pair in ties(query)} == {(1, 3), (2, 3)}


@pytest.fixture
def guest(load, monkeypatch):
    """Loads a record of The Duo, of which Bob is a member, and one of Solo with Bob in this role."""

    def run(role: str, *more: int) -> None:
        # Ann is on every record, so here she is in no band
        artists = {1: ("The Duo", [4], [], [], 2), 3: ("Ann O'Neil", [], [], [], 0)}
        monkeypatch.setattr(fake_discogs, "ARTISTS", fake_discogs.ARTISTS | artists)
        guest = {20: ("With a guest", [5], ["Rock"], ["Punk"], [(4, role)]), 21: ("Of his own", [1], ["Rock"], ["Punk"], [(4, role)])}
        monkeypatch.setattr(fake_discogs, "RELEASES", fake_discogs.RELEASES | guest)
        load(11, 21, *more)

    return run


def test_a_member_of_one_band_who_plays_on_a_record_of_another_artist_ties_them(guest, query, client):
    guest("Guitar", 20)

    assert query("SELECT id_artist FROM artist_vertex WHERE in_collection = 0") == [(4,)]
    assert ties(query) == {(1, 4, "member"), (4, 5, "credit")}
    assert on_the_way(client.get("/connections?artist=5&to=1").text) == [5, 4, 1]
    # In the list with the record
    assert in_list(client.get("/connections?artist=5").text)[4] == ("Bob", ["On the record"], [20])


@pytest.mark.parametrize(("role", "more"), [("Guitar", ()), ("Guitar", (14,)), ("Producer", (20,))])
def test_a_member_who_plays_with_their_own_band_only_or_produces_another_ties_nobody(guest, query, role, more):
    guest(role, *more)

    assert query("SELECT id_artist FROM artist_vertex WHERE in_collection = 0") == []


@pytest.mark.parametrize(("id_artist", "ties_them"), [(50, True), (355, False), (118760, False)])
def test_a_musician_without_a_name_ties_nobody(load, query, monkeypatch, id_artist, ties_them):
    asked = []
    monkeypatch.setattr(fake_discogs, "ARTISTS", {50: ("Max", [], [], [], 0)} | fake_discogs.ARTISTS)
    # The same drummer on six records, by two artists in turn
    monkeypatch.setattr(fake_discogs, "RELEASES", {
        2000 + i: (f"Record {i}", [(5, 7)[i % 2]], ["Rock"], ["Punk"], [(id_artist, "Drums")]) for i in range(6)
    })
    load(*range(2000, 2006), before=asked.append)

    assert (query(f"SELECT id_artist FROM artist_vertex WHERE id_artist = {id_artist}") == [(id_artist,)]) == ties_them
    assert any(f"/artists/{id_artist}" in url for url in asked) == ties_them


def test_the_network_is_the_same_after_a_second_load(load, query):
    tables = ("artist_vertex", "artist_edge")
    load(*EVERYTHING)
    first = [query(f"SELECT * FROM {table} ORDER BY ALL") for table in tables]

    load(*EVERYTHING)

    assert [query(f"SELECT * FROM {table} ORDER BY ALL") for table in tables] == first


@pytest.mark.parametrize("collection", [(), (14,)])
def test_a_collection_without_ties_says_so(load, client, collection):
    load(*collection)

    page = client.get("/connections")

    assert page.status_code == 200
    assert "no connections between your artists" in page.text


def test_a_database_from_before_the_network_says_so(load, client, query):
    from db_operations import DBStorage

    load(11, 12)
    file_db = query("SELECT file FROM duckdb_databases() d, pragma_database_list l WHERE l.name = d.database_name")[0][0]
    for table in ("artist_vertex", "artist_edge"):
        DBStorage(file_db).drop_table(table)

    assert "load it again" in client.get("/connections").text
    assert "/connections?artist" not in client.get("/artist/1").text


def test_the_page_of_an_artist_leads_to_its_connections(load, client):
    load(*EVERYTHING)

    assert "/connections?artist=1" in client.get("/artist/1").text


def test_around_an_artist_are_its_ties_with_the_records(load, client):
    load(*EVERYTHING)

    page = client.get("/connections?artist=3").text

    assert 'tabindex="-1">Ann O&#39;Neil</h1>' in page and "Ann O&#39;Neil: Bass" in page
    # The closest first: another name, the bands she is in, and those she is on a record of or with
    assert list(in_list(page)) == [7, 1, 2, 4, 5]
    assert in_list(page)[7][1] == ["Other name"] and in_list(page)[5][1:] == (["On the record"], [14])


def test_every_tie_is_in_the_list_with_its_kinds_and_records(load, client, query):
    names = {"name": "Other name", "member": "Member", "together": "Together on a record", "credit": "On the record"}
    load(*EVERYTHING)
    rows = query("SELECT id_artist_from, id_artist_to, relation_type, id_release FROM artist_edge")

    for id_artist in {id_ for row in rows for id_ in row[:2]}:
        expected = {}
        for one, other, tie, id_release in rows:
            if id_artist in (one, other):
                kinds, records = expected.setdefault(other if id_artist == one else one, (set(), set()))
                kinds.add(names[tie])
                records |= {id_release} - {None}
        page = client.get(f"/connections?artist={id_artist}").text
        assert {id_: (set(kinds), set(records)) for id_, (_, kinds, records) in in_list(page).items()} == expected
        assert f"tied to {len(expected)} <" in page


def test_the_ring_has_the_closest_and_the_page_says_of_how_many(load, client, app_dir):
    from db_operations import DBStorage

    load(*EVERYTHING)
    db = DBStorage(str(app_dir / "collection.db"))
    for id_ in range(100, 115):
        db.execute_sql(f"INSERT INTO artist_vertex BY NAME SELECT {id_} AS id_artist, 'Player {id_}' AS name_artist, 0 AS in_collection, 0 AS qty_collection_items")
        db.execute_sql(f"INSERT INTO artist_edge BY NAME SELECT 3 AS id_artist_from, {id_} AS id_artist_to, 'credit' AS relation_type, 14 AS id_release, 'x' AS detail")
        db.execute_sql(f"INSERT INTO artist_edge BY NAME SELECT {id_} AS id_artist_from, {id_ + 100} AS id_artist_to, 'member' AS relation_type")
        db.execute_sql(f"INSERT INTO artist_vertex BY NAME SELECT {id_ + 100} AS id_artist, 'Next {id_}' AS name_artist, 0 AS in_collection, 0 AS qty_collection_items")

    page = client.get("/connections?artist=3").text

    everyone = list(in_list(page))
    assert len(everyone) == 20 and "tied to 20 <" in page
    assert in_picture(page) == everyone[:12] and in_picture(page, "phone") == everyone[:6]
    assert "The picture has the 12 closest of 20." in page and "The picture has the 6 closest of 20." in page
    # Who comes next is tied to someone on the ring, and not to the middle
    behind = in_picture(page, part="net-planet is-next")
    assert behind and {id_ - 100 for id_ in behind} <= set(everyone[:12])


def test_the_page_opens_with_who_has_the_most_ties_in_the_collection(load, client):
    load(*EVERYTHING)

    page = client.get("/connections").text

    assert "Ann O&#39;Neil</h1>" in page and "tied to 5 <" in page


def test_a_kind_that_is_off_is_not_in_the_ring_nor_in_the_list(load, client):
    load(*EVERYTHING)

    page = client.get("/connections?artist=3&ties=member,name").text

    assert list(in_list(page)) == in_picture(page) == [7, 1, 2]
    assert "tied to 3 <" in page and "/collection_item/14" not in page
    assert re.findall(r'id="tie-(\w+)"[^>]*aria-checked="false"', page) == ["together", "credit"]
    # Who you go on to keeps the kinds
    assert all("ties=name,member" in address for address in re.findall(r'class="net-planet" [^>]*href="([^"]+)"', page))
    nothing = client.get("/connections?artist=3&ties=").text
    assert "No ties of these kinds." in nothing and not in_picture(nothing)


def test_who_is_in_the_middle_leads_to_the_page_they_have(load, client):
    load(11, 12)

    assert re.search(r'href="/artist/1">Open the page', client.get("/connections?artist=1").text)
    assert re.search(r'href="/person/3">Open the page', client.get("/connections?artist=3").text)


def test_the_address_of_everyone_opens_the_ring(load, client):
    load(*EVERYTHING)

    assert client.get("/connections?show=all&community=1").text == client.get("/connections").text


def test_an_address_with_two_steps_opens_the_same_page(load, client):
    load(*EVERYTHING)

    assert client.get("/connections?artist=1&steps=2").text == client.get("/connections?artist=1").text


@pytest.mark.parametrize("name", ["WIDE", "PHONE"])
def test_nobody_is_on_someone_else_in_the_picture(app_dir, name):
    from app_explorer.analytics import ring

    size = getattr(ring, name)
    for qty in range(1, size.most + 1):
        places = ring.on_ring(qty, size)
        boxes = [ring.box((0, 0), size), *(ring.box(place, size) for place in places)]
        half = size.next / 2
        found = [place for place in ring.behind([[places[i % qty]] for i in range(12)], places, size) if place]
        boxes += [(x - half, y - half, x + half, y + half) for x, y in found]
        assert len(places) == qty and len(found) == 12
        assert all(ring.room(one, other) > 0 for i, one in enumerate(boxes) for other in boxes[:i])
        assert all(abs(x) <= size.width / 2 and abs(y) <= size.height / 2 for a, b, c, d in boxes for x, y in ((a, b), (c, d)))


def test_the_way_between_two_artists_goes_along_the_ties_that_are_on(load, client):
    load(*EVERYTHING)

    assert on_the_way(client.get("/connections?artist=2&to=7").text) == [2, 3, 7]
    assert "No way leads" in client.get("/connections?artist=2&to=7&ties=member").text
    assert on_the_way(client.get("/connections?artist=2&to=2").text) == [2]


def test_an_artist_is_found_by_name(load, client):
    load(*EVERYTHING)

    assert "Connections of Ann" in client.get("/connections", query_string={"q": "o'neil"}).text
    assert "Which one?" in client.get("/connections?q=ann").text
    assert "No artist in the network" in client.get("/connections?q=nobody").text
    assert on_the_way(client.get("/connections?artist=2&to_q=annie").text) == [2, 3, 7]


@pytest.mark.parametrize("address", ["artist=999", "artist=x", "artist=1&to=999"])
def test_an_unknown_artist_is_not_found(load, client, address):
    load(*EVERYTHING)

    assert client.get(f"/connections?{address}").status_code == 404


@pytest.fixture
def larger(load, app_dir):
    """The network with ten more artists: 60 to 69 in the collection, of which each has one tie less than the one before."""
    from db_operations import DBStorage

    load(*EVERYTHING)
    db = DBStorage(str(app_dir / "collection.db"))
    vertices = [(60 + i, f"Star {i}", 1) for i in range(10)] + [(80 + i, f"Guest {i}", 0) for i in range(11)]
    for id_, name, is_mine in vertices:
        db.execute_sql(f"INSERT INTO artist_vertex BY NAME SELECT {id_} AS id_artist, '{name}' AS name_artist, {is_mine} AS in_collection, {is_mine} AS qty_collection_items")
    for i in range(10):
        for guest in range(11 - i):
            db.execute_sql(f"INSERT INTO artist_edge BY NAME SELECT {60 + i} AS id_artist_from, {80 + guest} AS id_artist_to, 'credit' AS relation_type, 14 AS id_release, 'x' AS detail")


def starts(page: str) -> list:
    """The ways in at the start: the name, and the address without the kinds of tie."""
    row = re.search(r'<nav class="net-starts".*?</nav>', page, re.S)
    found = re.findall(r'<a class="pill(?: is-more)?" href="([^"]+)" hx-get="\1">([^<]+)</a>', row[0]) if row else []
    return [(name, html.unescape(address)) for address, name in found]


WHY = "</b>: the best connected artist in your collection</p>"


def test_the_start_says_why_it_is_who_it_is_and_offers_others(larger, client):
    page = client.get("/connections").text

    assert f"<b>Star 0{WHY}" in page and "Star 0</h1>" in page and "tied to 11 <" in page
    assert starts(page) == [(f"Star {i}", f"/connections?artist={60 + i}") for i in range(1, 6)] + [("Another one", "/connections?another=60")]
    for name, address in starts(page):
        answer = client.get(address, follow_redirects=True)
        assert answer.status_code == 200 and in_picture(answer.text), name


@pytest.mark.parametrize("address", ["/connections?artist=60", "/connections?q=Star+0", "/connections?artist=60&to=61"])
def test_who_was_chosen_needs_no_reason(larger, client, address):
    page = client.get(address).text

    assert WHY not in page and starts(page) == [] and "net-back" not in page


def test_a_name_that_nobody_has_leaves_the_start_as_it_is(larger, client):
    page = client.get("/connections?q=nobody").text

    assert "No artist in the network is called" in page and WHY in page and len(starts(page)) == 6


def test_the_kinds_of_tie_do_not_change_the_start_and_stay_on(larger, client):
    page = client.get("/connections?ties=member,name").text

    assert WHY in page and "Star 0</h1>" in page
    assert len(starts(page)) == 6 and all("ties=name,member" in address for _, address in starts(page))
    assert "ties=name,member" in client.get("/connections?another=60&ties=name,member").location.replace("%2C", ",")
    # Another kind is a change of the start too, not a choice of who is in the middle
    assert all("artist=" not in address for address in re.findall(r'id="tie-\w+"[^>]*href="([^"]+)"', page))


def test_another_one_has_three_ties_and_is_never_the_one_in_the_middle(larger, client):
    found = {client.get("/connections?another=60").location for _ in range(120)}

    # Star 8 has three ties and Star 9 two. Ann and her bands have what the load gave them
    assert "/connections?artist=61" in found
    assert not found & {"/connections?artist=60", "/connections?artist=69", *(f"/connections?artist={id_}" for id_ in range(80, 91))}
    for address in found:
        assert int(re.search(r"tied to (\d+) <", client.get(address).text)[1]) >= 3


def test_in_a_small_network_there_is_no_way_in_that_leads_nowhere(load, client):
    load(11, 12)

    page = client.get("/connections").text

    assert WHY in page and "Another one" not in page
    assert client.get("/connections?another=1").location == "/connections"
    assert all(in_picture(client.get(address).text) for _, address in starts(page))
