"""Tests for the songs: which tracks are the same one, their page, the way to it from a record, and the search."""

import html
import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def shelf(records, app_dir):
    """Loads records and derives their songs. Each is an id, its artists, its tracks as (title, writers), and who is named with all of it."""

    def run(*rows: tuple) -> None:
        from app_explorer.discogs_extractor.derive_songs import DeriveSongs

        records(*[(row[0], row[1], ["Rock"], []) for row in rows])
        file_db = str(app_dir / "collection.db")
        db = DBStorage(file_db)
        for table in ("release_tracks", "release_track_artists", "release_credits"):
            db.execute_sql(f"DELETE FROM {table}")

        def named(id_release: int, writers: list, position: str | None = None) -> None:
            for name in writers:
                name, _, role = name.partition(":")
                values = f"{id_release}, '{name}', '{role or 'Written-By'}', {700 + len(name)}"
                if position:
                    db.execute_sql(f"INSERT INTO release_track_artists (id_release, name_artist, role, id_artist, position) VALUES ({values}, '{position}')")
                else:
                    db.execute_sql(f"INSERT INTO release_credits (id_release, name_artist, role, id_artist) VALUES ({values})")

        for id_release, _, tracks, *whole in rows:
            db.execute_sql(f"UPDATE collection_items SET year_released = {1950 + id_release} WHERE id_release = {id_release}")
            for number, (title, writers) in enumerate(tracks, 1):
                position = "" if writers is None else f"A{number}"
                text = title.replace("'", "''")
                db.execute_sql(f"INSERT INTO release_tracks (id_release, position, title, duration) VALUES ({id_release}, '{position}', '{text}', '3:0{number}')")
                named(id_release, writers or [], position)
            named(id_release, whole[0] if whole else [])
        db.execute_sql("DELETE FROM artist_masters")
        DeriveSongs(file_db).process()

    return run


@pytest.fixture
def songs(app_dir):
    """Opens the database at each question: a load puts another in its place."""
    from app_explorer.analytics import Songs

    class Asked:
        def __getattr__(self, name: str):
            return getattr(Songs(file_db=str(app_dir / "collection.db")), name)

    return Asked()


def ids(versions: list) -> list:
    return [one["id_release"] for one in versions]


def test_a_song_has_all_albums_with_its_title_and_a_writer_in_common(shelf, songs):
    shelf(
        (3, [503], [("My Song", ["Ann Bee"])]),
        (1, [501], [("Other", ["Ann Bee"]), ("My Song (Live)", ["Ann Bee", "Cee Dee"])]),
        (2, [502], [("MY SÓNG!", ["Cee Dee"])]),
        (4, [504], [("My Song", [])], ["Ann Bee"]),
        (5, [505], [("My Songs", ["Ann Bee"])]),
    )

    [song] = songs.find()["songs"]
    page = songs.song(song["key"])

    assert (song["key"], song["title"], song["qty_albums"], song["qty_artists"]) == ("my-song", "My Song", 4, 4)
    # From old to new, and 4 by who is named with the whole record
    assert ids(page["known"]) == [1, 2, 3, 4] and page["unknown"] == [] and page["others"] == []
    assert sorted(page["writers"]) == ["Ann Bee", "Cee Dee"]
    assert (page["known"][0]["position"], page["known"][0]["duration"], page["known"][0]["year"]) == ("A2", "3:02", 1951)


def test_two_songs_with_one_title_have_a_page_each(shelf, songs, client):
    shelf(
        (1, [501], [("My Girl", ["Smokey Robinson"])]), (2, [502], [("My Girl", ["Smokey Robinson"])]), (3, [503], [("My Girl", ["Smokey Robinson"])]),
        (4, [504], [("My Girl", ["Mike Barson"])]), (5, [505], [("My Girl", ["Mike Barson"])]),
        (6, [506], [("My Girl", [])]), (7, [507], [("My Girl", [])]),
    )

    assert [song["key"] for song in songs.find("my girl")["songs"]] == ["my-girl-robinson", "my-girl", "my-girl-barson"]
    first = songs.song("my-girl-robinson")
    assert ids(first["known"]) == [1, 2, 3] and first["unknown"] == []
    assert [other["key"] for other in first["others"]] == ["my-girl", "my-girl-barson"]
    assert ids(songs.song("my-girl")["unknown"]) == [6, 7]
    assert 'href="/song/my-girl-barson"' in client.get("/song/my-girl-robinson").text


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Rodgers & Hart", "Richard Rodgers"), ("Rodgers & Hart", "Lorenz Hart"), ("George & Ira Gershwin", "George Gershwin"),
        ("Lennon-McCartney", "Paul McCartney"), ("Maxwell Anderson-Kurt Weill", "Kurt Weill"), ("Jimmy McHugh & Dorothy Fields", "Dorothy Fields"),
        ("Goffin And King", "Carole King"), ("Jacques Prevert (2)", "Jacques Prévert"), ("Sammy Davis Jr.", "Sammy Davis"),
    ],
)
def test_a_pair_of_writers_and_each_by_themselves_are_the_same(shelf, songs, one, other):
    shelf((1, [501], [("A Tune", [one])]), (2, [502], [("A Tune", [other])]))

    assert ids(songs.song("a-tune")["known"]) == [1, 2]


@pytest.mark.parametrize(("one", "other"), [("George & Ira Gershwin", "Boy George"), ("Jean-Jacques Goldman", "Jean"), ("Ann Bee:Written-By [Sample]", "Ann Bee")])
def test_a_first_name_or_a_sample_makes_no_song_the_same(shelf, songs, one, other):
    shelf((1, [501], [("A Tune", [one])]), (2, [502], [("A Tune", [other])]))

    found = songs.song("a-tune")

    assert found is None or ids(found["known"]) == [2]


def test_each_writer_is_named_once(shelf, songs):
    shelf(
        (1, [501], [("A Tune", ["Rodgers & Hart"]), ("Second", ["Rodgers & Hart"])]),
        (2, [502], [("A Tune", ["Richard Rodgers", "Lorenz Hart"]), ("Second", ["Richard Rodgers"])]),
        # Everyone who wrote something on it
        (3, [503], [("A Tune", [])], ["Lorenz Hart", "Some Else"]),
    )

    assert songs.song("a-tune")["writers"] == ["Lorenz Hart", "Richard Rodgers"]
    assert songs.song("second")["writers"] == ["Richard Rodgers", "Hart"]


def test_what_has_only_the_title_in_common_is_apart_and_says_why(shelf, songs, client):
    shelf((1, [501], [("A Tune", ["Ann Bee"])]), (2, [502], [("A Tune", ["Ann Bee"])]), (3, [503], [("A Tune", [])]))

    page = client.get("/song/a-tune").text
    known, _, rest = page.partition('id="same-title"')

    assert "Record 1" in known and "Record 2" in known and "Record 3" not in known
    assert "Record 3" in rest and "Discogs does not say who wrote these." in rest


def test_it_takes_two_artists_and_an_album_is_there_once(shelf, songs, query, app_dir):
    from app_explorer.discogs_extractor.derive_songs import DeriveSongs

    shelf(
        (1, [501], [("Alone", ["Ann Bee"]), ("A Tune", ["Ann Bee"]), ("A Tune (Take 2)", ["Ann Bee"])]),
        (2, [501], [("Alone", ["Ann Bee"]), ("A Tune", ["Ann Bee"])]),
        (3, [502], [("A Tune", ["Ann Bee"])]),
    )
    assert [song["words"] for song in songs.find()["songs"]] == ["a tune"]
    assert ids(songs.song("a-tune")["known"]) == [1, 2, 3]
    assert {place: one["qty"] for place, one in songs.of_record(1).items()} == {1: 1, 2: 1}
    assert songs.of_record(3)[0]["qty"] == 2

    # 1 and 2 become pressings of one album, and 502 a group named after 501
    file_db = str(app_dir / "collection.db")
    DBStorage(file_db).execute_sql("UPDATE collection_items SET id_master = 77 WHERE id_release IN (1, 2)")
    DeriveSongs(file_db).process()
    assert ids(songs.song("a-tune")["known"]) == [1, 3] and songs.of_record(2)[1]["qty"] == 1
    DBStorage(file_db).execute_sql("UPDATE artist SET name_artist = 'Player 501 Quartet' WHERE id_artist = 502")
    DBStorage(file_db).execute_sql("INSERT INTO artist_members (id_artist, id_member, name_member) VALUES (502, 501, 'Player 501')")
    DeriveSongs(file_db).process()
    assert songs.find()["qty"] == 0


def test_what_is_no_song_is_left_out(shelf, songs):
    names = ["Untitled", "Intro", "Medley: One - Two", "Track 1", "12", "Bonus Tracks", "...", "No Way", "1999"]
    tracks = [(name, ["Ann Bee"]) for name in names] + [("A Suite", None)]
    shelf((1, [501], tracks), (2, [502], tracks), (3, [194], [("No Way", ["Ann Bee"])]))

    assert sorted(song["title"] for song in songs.find()["songs"]) == ["1999", "No Way"]
    # Not the record by "Various"
    assert ids(songs.song("no-way")["known"]) == [1, 2]


def test_the_page_of_a_record_leads_to_its_songs(shelf, client):
    shelf((1, [501], [("A Tune", ["Ann Bee"]), ("Mine", ["Ann Bee"])]), (2, [502], [("A Tune", ["Ann Bee"])]), (3, [503], [("A Tune", ["Ann Bee"])]))

    links = re.findall(r'<a class="pill turntable-song" href="([^"]+)">([^<]*)<', client.get("/collection_item/1").text)

    assert links == [("/song/a-tune", "on 2 more")]
    page = client.get(links[0][0])
    assert page.status_code == 200 and "3 albums of yours, by 3 artists. Written by Ann Bee." in re.sub(r"\s+", " ", page.text)


def test_a_version_has_the_video_of_its_track(shelf, client, app_dir):
    shelf((1, [501], [("A Tune", ["Ann Bee"]), ("Mine", ["Ann Bee"])]), (2, [502], [("A Tune", ["Ann Bee"])]))
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DELETE FROM release_videos")
    db.execute_sql("INSERT INTO release_videos (id_release, title, url_video) VALUES (1, 'Me - Mine', 'https://youtu.be/m'), (1, 'Me - A Tune', 'https://youtu.be/t')")

    page = client.get("/song/a-tune").text

    assert re.findall(r'class="pill" href="(https://youtu[^"]+)"', page) == ["https://youtu.be/t"]


def test_songs_finds_a_title(shelf, client, web, monkeypatch):
    shelf(*[(id_, [500 + id_], [(title, ["Ann Bee"]) for title in ("The Moon", "Moon River", "Blue") if title != "Blue" or id_ < 3]) for id_ in (1, 2, 3)])

    def titles(address: str) -> list:
        return [html.unescape(title) for title in re.findall(r'<a href="/song/[^"]+">([^<]+)<', client.get(address).text)]

    # By the most artists, and with a text what begins with it first
    assert titles("/songs") == ["Moon River", "The Moon", "Blue"]
    assert titles("/songs?q=moon") == ["Moon River", "The Moon"] and titles("/songs_search?q=the+MOON") == ["The Moon"]
    assert client.get("/songs_search?q=moon").headers["HX-Replace-Url"] == "/songs?q=moon"
    assert "Nothing found." in client.get("/songs?q=sun").text


def test_before_a_load_has_looked_nothing_breaks(shelf, client, app_dir):
    shelf((1, [501], [("A Tune", ["Ann Bee"])]))
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DROP TABLE song")
    db.execute_sql("DROP TABLE song_track")

    assert "The next load does." in client.get("/songs").text
    assert client.get("/collection_item/1").status_code == 200
    assert client.get("/song/a-tune").status_code == 404


def test_an_artist_without_a_page_has_no_link_on_the_page_of_a_song(shelf, client):
    shelf((1, [501, 194], [("A Tune", ["Ann Bee"])]), (2, [502], [("A Tune", ["Ann Bee"])]))

    page = client.get("/song/a-tune").text

    assert 'href="/artist/501"' in page and "Various" in page
    assert 'href="/artist/194"' not in page
