"""Tests for the network of artists: how a load derives it, and the pages that show it."""

import pytest

EVERYTHING = (11, 12, 13, 14, 15, 16)


def ties(query):
    rows = query("SELECT DISTINCT id_artist_from, id_artist_to, relation_type FROM artist_edge")
    return set(rows)


@pytest.mark.parametrize(
    ("role", "parts"),
    [
        ("Piano [Grand, Steinway], Liner Notes", ["Piano"]),
        ("Written-By", []),
        ("Recorded By, Mixed By", []),
        ("Arranged By, Producer", ["Arranged By", "Producer"]),
        ("Executive-Producer", []),
        ("", []),
        (None, []),
    ],
)
def test_only_some_roles_put_someone_on_the_record(app_dir, role, parts):
    from app_explorer.discogs_extractor.roles import on_the_record

    assert on_the_record(role) == parts


def test_a_producer_does_not_play(app_dir):
    from app_explorer.discogs_extractor.roles import plays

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

    outside = query("SELECT id_artist, id_community FROM artist_vertex WHERE in_collection = 0")
    assert outside == [(3, 1)]
    assert {pair[:2] for pair in ties(query)} == {(1, 3), (2, 3)}


def test_a_community_is_named_after_artists_of_the_collection_first(load, query):
    load(11, 12)

    (name,) = query("SELECT name_community FROM artist_community")[0]
    assert name.split(", ")[2] == "Ann O'Neil"


def test_every_tied_artist_is_in_one_community_of_the_right_size(load, query):
    load(*EVERYTHING)

    counted = query("SELECT id_community, COUNT(*) FROM artist_vertex WHERE id_community IS NOT NULL GROUP BY ALL")
    assert sorted(counted) == sorted(query("SELECT id_community, qty_artists FROM artist_community"))
    assert sum(size for _, size in counted) == 6


def test_every_tied_artist_has_a_place_of_its_own(load, query):
    load(*EVERYTHING)

    places = query("SELECT x, y FROM artist_vertex")
    assert len(set(places)) == 6
    assert all(x is not None and y is not None for x, y in places)


def test_the_network_is_the_same_after_a_second_load(load, query):
    tables = ("artist_vertex", "artist_edge", "artist_community")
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
    assert client.get("/connections/network.json").json["links"] == []


def test_a_database_from_before_the_network_says_so(load, client, query):
    from db_operations import DBStorage

    load(11, 12)
    file_db = query("SELECT file FROM duckdb_databases() d, pragma_database_list l WHERE l.name = d.database_name")[0][0]
    for table in ("artist_vertex", "artist_edge", "artist_community"):
        DBStorage(file_db).drop_table(table)

    assert "load it again" in client.get("/connections").text
    assert "/connections?artist" not in client.get("/artist/1").text


def test_the_page_of_an_artist_leads_to_its_connections(load, client):
    load(*EVERYTHING)

    assert "/connections?artist=1" in client.get("/artist/1").text


def test_around_an_artist_are_its_ties_with_the_records(load, client):
    load(*EVERYTHING)

    page = client.get("/connections?artist=3").text

    assert "Connections of Ann O&#39;Neil" in page
    assert "/collection_item/14" in page
    assert "Ann O&#39;Neil: Bass" in page


def test_the_way_between_two_artists_goes_along_the_ties_that_are_on(load, client):
    load(*EVERYTHING)

    assert 'data-way="2,3,7"' in client.get("/connections?artist=2&to=7").text
    assert "No way leads" in client.get("/connections?artist=2&to=7&ties=member").text
    assert 'data-way="2"' in client.get("/connections?artist=2&to=2").text


def test_an_artist_is_found_by_name(load, client):
    load(*EVERYTHING)

    assert "Connections of Ann" in client.get("/connections", query_string={"q": "o'neil"}).text
    assert "Which one?" in client.get("/connections?q=ann").text
    assert "No artist in the network" in client.get("/connections?q=nobody").text
    assert 'data-way="2,3,7"' in client.get("/connections?artist=2&to_q=annie").text


@pytest.mark.parametrize("address", ["artist=999", "artist=x", "artist=1&to=999"])
def test_an_unknown_artist_is_not_found(load, client, address):
    load(*EVERYTHING)

    assert client.get(f"/connections?{address}").status_code == 404


def test_the_drawing_gets_the_whole_network(load, client):
    load(*EVERYTHING)

    data = client.get("/connections/network.json").json

    assert {a["id"] for a in data["artists"]} == {1, 2, 3, 4, 5, 7}
    link = next(x for x in data["links"] if (x["one"], x["other"]) == (3, 5))
    assert link["ties"] == ["credit"]
    assert link["records"][0]["title"] == "Fourth"
