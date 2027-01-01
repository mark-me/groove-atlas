"""Tests for the stars of the explorer that a load makes: who they are, where they are, and that they stay there."""

import fake_discogs
import pytest

PLACES = "SELECT id_star, x, y, z FROM star ORDER BY id_star"


def _by(name: str, id_album: int, role: str = "Appearance", **fields) -> dict:
    return fake_discogs._by_solo(id_album, f"Album {id_album}", role=role, artist=name, **fields)


@pytest.fixture
def lists(monkeypatch):
    """Says what the artists are on, besides their own records: by the id of the artist."""

    def say(given: dict) -> None:
        monkeypatch.setattr(fake_discogs, "LISTS", given)
        monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", given.get(5, []))

    return say


def test_your_artists_are_lit_and_who_they_made_albums_with_are_dark(load, query):
    load(11, 14)

    stars = dict(query("SELECT name, qty_own > 0 FROM star"))

    assert stars == {"The Duo": True, "Solo": True, "Someone else": False}


def test_nobody_in_particular_is_no_star(load, query, lists):
    lists({5: [_by(name, 300 + n) for n, name in enumerate(("Various", "Unknown Artist", "various artists", "No Artist", "Real"))]})
    load(14, 17, 18)

    assert {name for (name,) in query("SELECT name FROM star")} == {"Solo", "Real"}


def test_a_variation_of_a_name_is_the_same_star(load, query, lists):
    lists({5: [_by("Some One (3)", 301), _by("Some One*", 302), _by("SOME ONE", 303)]})
    load(14)

    assert query("SELECT COUNT(*) FROM star WHERE qty_own = 0") == [(1,)]


def test_an_album_by_one_of_yours_is_theirs_also_when_another_is_a_guest_on_it(load, query, lists):
    lists({5: [_by("The Duo", 301)]})
    load(11, 14)

    assert query("SELECT s.name, a.is_own FROM star_album a JOIN star s USING (id_star) WHERE id_album = 301") == [("The Duo", False)]


def test_who_plays_on_a_record_of_yours_is_tied_to_it_and_who_made_its_cover_is_not(load, query):
    load(11)

    # 3 plays the guitar, and 4 made the artwork
    assert query("SELECT type, id_album, id_artist, kind FROM star_tie WHERE id_album = 11") == [("release", 11, 3, "plays")]
    assert query("SELECT name, id_star FROM star_person WHERE id_artist = 3") == [("Ann O'Neil", None)]


def test_what_someone_did_on_an_album_by_others_is_known(load, query, lists):
    lists({5: [_by("A", 301), _by("B", 302, "TrackAppearance"), _by("C", 303, "Producer"), _by("D", 304, "Remix"), _by("E", 305, "UnofficialRelease")]})
    load(14)

    assert query("SELECT id_album, kind FROM star_tie WHERE id_artist = 5 ORDER BY 1") == [(301, "credit"), (302, "track"), (303, "producer"), (304, "remix")]


def test_two_loads_of_the_same_collection_give_the_same_universe(load, query, app_dir):
    tables = ("star", "star_person", "star_album", "star_tie")
    load(11, 12, 14)
    first = [query(f"SELECT * FROM {name}") for name in tables]
    query_places = query(PLACES)

    # Also without the places of before
    from app_explorer.discogs_extractor.derive_stars import DeriveStars
    from db_operations import DBStorage

    file_db = str(app_dir / "collection.db")
    for name in tables:
        DBStorage(file_db).drop_table(name)
    DeriveStars(file_db).process()

    assert query(PLACES) == query_places
    assert [query(f"SELECT * FROM {name}") for name in tables] == first


def test_albums_made_in_parts_are_the_same(load, query, app_dir, monkeypatch):
    from app_explorer.discogs_extractor import derive_stars

    load(11, 12, 14)
    whole = query("SELECT * FROM star_album"), query("SELECT * FROM star_tie")

    monkeypatch.setattr(derive_stars, "AT_ONCE", 1)
    derive_stars.DeriveStars(str(app_dir / "collection.db")).process()

    assert len(whole[0]) > 2
    assert (query("SELECT * FROM star_album"), query("SELECT * FROM star_tie")) == whole


@pytest.mark.parametrize("step", ["_albums", "_ties", "_stars"])
def test_a_load_that_stops_halfway_leaves_the_universe_of_before(load, query, monkeypatch, step):
    from app_explorer.discogs_extractor.derive_stars import DeriveStars

    tables = ("star", "star_person", "star_album", "star_tie")
    load(11, 14)
    before = [query(f"SELECT * FROM {name}") for name in tables]

    def stop(*_):
        raise RuntimeError("stopped")

    with monkeypatch.context() as patch:
        patch.setattr(DeriveStars, step, stop)
        with pytest.raises(RuntimeError):
            load(11, 12, 14, 16)
    assert [query(f"SELECT * FROM {name}") for name in tables] == before

    # The one that goes on has the places of before too
    load(11, 12, 14, 16)
    after = {row[0]: row for row in query(PLACES)}
    assert len(after) > len(before[0])
    assert all(after[row[1]][1:] == row[-3:] for row in before[0])


def test_a_star_stays_where_it_is_when_a_load_adds_others(load, query, lists):
    lists({5: [_by("Dark", 301)], 2: [_by("Dark", 302)]})
    load(14)
    before = {row[0]: row for row in query(PLACES)}

    load(11, 12, 14, 16)
    after = {row[0]: row for row in query(PLACES)}

    assert len(after) > len(before)
    # Now two of yours are tied to the dark one, which would bring it closer
    assert query("SELECT qty_ties FROM star WHERE name = 'Dark'") == [(2,)]
    assert {id_: after[id_] for id_ in before} == before


def test_an_artist_you_buy_a_record_of_is_lit_at_the_same_star(load, query, lists):
    lists({5: [_by("The Duo", 301)]})
    load(14)
    [dark] = query("SELECT id_star, x, y, z, qty_own FROM star WHERE name = 'The Duo'")

    load(11, 14)
    [lit] = query("SELECT id_star, x, y, z, qty_own FROM star WHERE name = 'The Duo'")

    assert dark[-1] == 0 and lit[-1] > 0
    assert dark[:-1] == lit[:-1]


def test_of_two_with_one_name_who_was_there_first_keeps_the_star(load, query, monkeypatch):
    monkeypatch.setattr(fake_discogs, "ARTISTS", fake_discogs.ARTISTS | {51: ("Solo (2)", [], [], [], 0), 4: ("Solo (3)", [], [], [], 0)})
    monkeypatch.setattr(fake_discogs, "RELEASES", fake_discogs.RELEASES | {51: ("By a namesake", [51], ["Rock"], [], []), 52: ("By another", [4], ["Rock"], [], [])})
    load(51)
    [(first,)] = query("SELECT id_star FROM star_person WHERE id_artist = 51")

    load(14, 51, 52)
    stars = {id_artist: (id_star, name) for id_artist, id_star, name in query("SELECT id_artist, id_star, name FROM star_person WHERE id_star IS NOT NULL")}

    # 4 has the lowest number at Discogs, and would be the first otherwise
    assert stars[51] == (first, "Solo") and stars[4][1] == "Solo (3)"
    assert len({id_star for id_star, _ in stars.values()}) == 3


def test_the_time_of_an_artist_is_the_early_quarter_of_their_albums(load, query, lists):
    lists({5: [_by("Old", 300 + n) | {"year": year} for n, year in enumerate((0, 1959, 1961, 1997, 2005, 2015))]})
    load(14)

    assert query("SELECT year FROM star WHERE name = 'Old'") == [(1961,)]


def test_a_collection_without_any_artist_has_no_stars(load, query):
    load(18)

    assert query("SELECT COUNT(*) FROM star") == [(0,)]
