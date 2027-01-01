"""Tests for the instruments: what is one, on how many albums, who plays it, and the drawing of the stage."""

import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def played(app_dir):
    from app_explorer.instruments import played

    return played


@pytest.fixture
def credits(records, app_dir):
    """Loads records, and gives them these credits only: a release, a person, a role, and whether it is on a track."""

    def run(albums: list, *rows: tuple) -> None:
        records(*[(id_, [500], ["Rock"], []) for id_ in albums])
        db = DBStorage(str(app_dir / "collection.db"))
        for table in ("release_track_artists", "release_credits"):
            db.execute_sql(f"DELETE FROM {table}")
        for id_release, person, role, *on_track in rows:
            table = "release_track_artists" if on_track else "release_credits"
            db.execute_sql(
                f"INSERT INTO {table} (id_release, id_artist, name_artist, role) VALUES ({id_release}, {person or 'NULL'}, 'Player {person}', '{role}')"
            )

    return run


@pytest.fixture
def instruments(app_dir):
    """Opens the database at each question: a load puts another in its place."""
    from app_explorer.analytics import Instruments

    return lambda: Instruments(file_db=str(app_dir / "collection.db"))


@pytest.mark.parametrize(("role", "names"), [
    ("Vibraphone", {"Vibraphone"}),
    ("Contrabass", {"Double Bass"}),
    ("Acoustic Bass", {"Double Bass"}),
    ("Bass [Upright Bass]", {"Double Bass"}),
    ("Bass [Fuzz]", {"Bass"}),
    ("Bass", {"Bass"}),
    ("Electric Bass", {"Bass Guitar"}),
    ("Fiddle", {"Violin"}),
    ("Organ [Hammond B-3]", {"Hammond Organ"}),
    ("Electric Organ [Farfisa]", {"Organ"}),
    ("Electric Piano [Fender Rhodes Piano]", {"Fender Rhodes"}),
    ("Electric Piano [Wurlitzer]", {"Wurlitzer"}),
    ("Synthesizer [Korg Ms20, Mini Moog]", {"Moog"}),
    ("Lead Vocals, Guitar [Solo], Liner Notes", {"Vocals", "Guitar"}),
    ("Saxophone", {"Saxophone"}),
])
def test_a_role_gives_the_right_instrument(played, role, names):
    assert played(role) == names


@pytest.mark.parametrize("role", ["Performer", "Featuring", "Orchestra", "Producer", "Written-By", "Conductor", "Guitar Technician", "", None])
def test_what_is_no_instrument_is_not_there(played, role):
    assert played(role) == set()


def test_every_name_is_there_once(app_dir):
    from app_explorer.instruments import BY_KEY, SECTIONS

    names = [name for instruments in SECTIONS.values() for one, others in instruments.items() for name in (one, *others)]

    assert len({name.casefold() for name in names}) == len(names)
    assert len(BY_KEY) == sum(map(len, SECTIONS.values()))


def test_an_album_counts_once(credits, instruments, app_dir):
    credits(
        [3000, 3001, 3002],
        # On two tracks and on the whole of it
        (3000, 601, "Drums"), (3000, 601, "Drums", True), (3000, 602, "Drums, Tambourine", True),
        # Another pressing of the same album
        (3001, 601, "Drums"), (3002, 601, "Guitar"),
        # Someone without a number is not in it
        (3002, None, "Theremin"),
    )
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("UPDATE collection_items SET id_master = CASE WHEN id_release < 3002 THEN 77 ELSE 78 END")
    db.execute_sql("UPDATE release SET id_master = CASE WHEN id_release < 3002 THEN 77 ELSE 78 END")

    found = instruments().on_stage()

    assert {one["name"]: one["qty"] for section in found["sections"] for one in section["instruments"]} == {"Drums": 1, "Tambourine": 1, "Guitar": 1}
    assert (found["qty"], found["qty_albums"], found["qty_all"]) == (3, 2, 2)
    drums = instruments().instrument("drums")
    assert [(one["id_artist"], one["qty_records"]) for one in drums["players"]] == [(601, 1), (602, 1)]


def test_who_plays_it_on_the_most_albums_comes_first(credits, instruments):
    credits([3000, 3001, 3002], (3000, 601, "Drums"), (3001, 602, "Drums"), (3002, 602, "Drums"), (3002, 601, "Bass"))

    drums = instruments().instrument("drums")

    assert [(one["id_artist"], one["qty_records"], len(one["records"])) for one in drums["players"]] == [(602, 2, 2), (601, 1, 1)]
    assert instruments().instrument("theremin") is None and instruments().instrument("nothing") is None


def test_two_names_of_someone_are_one_player(credits, instruments, app_dir):
    credits([3000, 3001], (3000, 601, "Drums"), (3001, 602, "Drums"))
    db = DBStorage(str(app_dir / "collection.db"))
    db.store_rows("same_artist", {"id_artist": "BIGINT", "id_one": "BIGINT"}, [(602, 601)])

    [player] = instruments().instrument("drums")["players"]

    assert (player["id_artist"], player["qty_records"]) == (601, 2)


def test_the_list_has_every_instrument_and_the_stage_the_same_numbers(credits, client):
    roles = ("Trumpet", "Cornet", "Flugelhorn", "Trombone", "Bass Trombone", "French Horn", "Tuba", "Euphonium")
    credits([3000, 3001], *((3000, 601, role) for role in roles), (3001, 602, "Trumpet"), (3001, 602, "Vocals"))

    page = client.get("/instruments").text
    stage, listed = page.split('class="instruments-list"')

    def keys(html: str) -> list:
        return re.findall(r'href="/instrument/([\w-]+)"', html)

    assert len(keys(listed)) == 9 and set(keys(stage)) < set(keys(listed))
    assert "9 instruments, on 2 of your 2 albums." in page
    assert "<title>Trumpet: 2 albums</title>" in stage
    # The first seven of a section, and the others behind a button
    assert re.search(r"<summary[^>]*>1 more", listed)


def test_the_stage_keeps_instruments_apart(app_dir):
    from app_explorer.analytics.stage import HEIGHT, ROWS, WIDTH, stage

    sections = [
        {"name": name, "instruments": [{"name": f"{name} {i}", "key": f"{i}", "qty": 700 // (i + 1)} for i in range(12)]} for row in ROWS for name, _ in row
    ]

    found = stage(sections)

    circles = [one for section in found["sections"] for one in section["instruments"]]
    assert len(circles) == sum(qty for row in ROWS for _, qty in row)
    assert all(one["r"] <= one["x"] <= WIDTH - one["r"] and one["r"] <= one["y"] <= HEIGHT for one in circles)
    for i, one in enumerate(circles):
        for other in circles[i + 1:]:
            assert (one["x"] - other["x"]) ** 2 + (one["y"] - other["y"]) ** 2 > (one["r"] + other["r"]) ** 2


def test_the_first_players_and_then_all_of_them(credits, client):
    credits([3000], *((3000, 600 + i, "Drums") for i in range(9)))

    page = client.get("/instrument/drums").text
    assert page.count('href="/person/') == 8 and "Show all 9 players" in page

    assert client.get("/instrument/drums?page=1").text.count('href="/person/') == 9
    assert client.get("/instrument/nothing").status_code == 404
    assert client.get("/person/600").status_code == 200


def test_the_page_of_a_record_leads_to_its_instruments(credits, client):
    credits([3000], (3000, 601, "Organ [Hammond], Fiddle"), (3000, 602, "Performer"))

    page = client.get("/collection_item/3000").text

    assert '<a href="/instrument/hammond-organ">Hammond Organ</a>, <a href="/instrument/violin">Fiddle</a>' in page
    assert "Performer" in page and "/instrument/performer" not in page


def test_without_instruments_the_page_says_so(credits, client):
    credits([3000], (3000, 601, "Performer"))

    assert "does not say for any of your albums who plays what" in client.get("/instruments").text


def test_an_instrument_in_a_sentence_keeps_the_names_in_it(app_dir):
    from app_explorer.instruments import in_a_sentence

    names = ("Tenor Saxophone", "Hammond Organ", "French Horn", "Fender Rhodes", "Jew's Harp")
    assert [in_a_sentence(name) for name in names] == ["tenor saxophone", "Hammond organ", "French horn", "Fender Rhodes", "Jew's harp"]
