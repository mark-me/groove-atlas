"""Tests for the galaxies: how a load divides the albums, and what stays where it was."""

import numpy as np
import pytest

from db_operations import DBStorage

# Three corners of a collection: the first release, the artists, the styles and the players of each
CORNERS = ((3000, 100, ("Bop", "Modal"), 50), (4000, 110, ("Dub", "Roots"), 60), (5000, 120, ("Ambient", "Drone"), 70))
LOOSE = 6000


@pytest.fixture
def universe(app_dir):
    from app_explorer.discogs_extractor import universe

    return universe


@pytest.fixture
def derive(app_dir):
    """Changes the database and derives the galaxies again; gives the place of each album by its release."""

    def run(*statements: str) -> dict:
        from app_explorer.discogs_extractor.derive_universe import DeriveUniverse

        db = DBStorage(str(app_dir / "collection.db"))
        for sql in statements:
            db.execute_sql(sql)
        DeriveUniverse(file_db=str(app_dir / "collection.db")).process()
        return {row["id_release"]: row for row in db.read_sql("SELECT * FROM album_place").to_dicts()}

    return run


@pytest.fixture
def corners(records, derive):
    """A collection with three corners of twelve albums, and one that has nothing to do with any."""

    def run() -> dict:
        rows = [
            (first + i, [artist + i % 6], [styles[i % 2]] if i % 3 else list(styles), [player + i % 4, player + (i + 1) % 4])
            for first, artist, styles, player in CORNERS
            for i in range(12)
        ]
        records(*rows, (LOOSE, [130], None, []))
        # The one who is on every record of the made-up Discogs would tie them all
        return derive("DELETE FROM release_track_artists", "DROP TABLE album_place")

    return run


def where(places: dict) -> dict:
    return {id_: (row["id_galaxy"], row["id_group"], row["is_outsider"]) for id_, row in places.items()}


def blocks(*sizes: int, between: float = 0.0) -> np.ndarray:
    """Ties of albums that are all alike within their block."""
    tied = np.full((sum(sizes), sum(sizes)), between)
    start = 0
    for size in sizes:
        tied[start:start + size, start:start + size] = 1
        start += size
    np.fill_diagonal(tied, 0)
    return tied


def test_every_album_has_a_place_or_is_loose(corners, query):
    places = corners()

    assert len(places) == 37
    galaxies = [{places[first + i]["id_galaxy"] for i in range(12)} for first, *_ in CORNERS]
    assert sorted(galaxies, key=min) == [{1}, {2}, {3}]
    loose = places.pop(LOOSE)
    assert (loose["id_galaxy"], loose["id_group"], loose["place"]) == (None, None, None)
    seats = {}
    for row in places.values():
        seats.setdefault((row["id_galaxy"], row["id_group"]), []).append(row["place"])
    assert all(sorted(found) == list(range(len(found))) for found in seats.values())
    assert not any(row["is_new"] for row in places.values())

    named = query("SELECT id_galaxy, names_artist, names_style, qty_albums FROM galaxy WHERE id_group IS NULL")
    assert len(named) == 3
    for id_galaxy, artists, styles, qty in named:
        (_, artist, both, _), = (corner for corner in CORNERS if places[corner[0]]["id_galaxy"] == id_galaxy)
        assert artists == [f"Player {artist}", f"Player {artist + 1}"]
        assert set(styles) == set(both) and qty == 12


def test_a_new_record_leaves_all_others_where_they_were(corners, derive):
    corners()
    out = "CREATE OR REPLACE TABLE kept AS SELECT * FROM collection_items WHERE id_release = 4003"
    before = derive(out, "DELETE FROM collection_items WHERE id_release = 4003")
    assert 4003 not in before
    # One is 2.7% of 37
    after = derive("INSERT INTO collection_items SELECT * FROM kept")

    new = after.pop(4003)
    assert new["is_new"] and new["id_galaxy"] == after[4000]["id_galaxy"]
    assert where(after) == where(before)
    order = sorted(before, key=lambda id_: before[id_]["place"] or 0)
    for first, *_ in CORNERS:
        mine = [id_ for id_ in order if first <= id_ < first + 12 and id_ in after]
        assert sorted(mine, key=lambda id_: after[id_]["place"]) == sorted(mine, key=lambda id_: before[id_]["place"])
    assert derive() == after | {4003: new}


def test_with_many_new_ones_everything_is_divided_again_and_keeps_its_number(corners, derive):
    corners()
    before = derive("CREATE OR REPLACE TABLE kept AS SELECT * FROM collection_items WHERE id_release IN (3003, 4003, 5003)",
                    "DELETE FROM collection_items WHERE id_release IN (3003, 4003, 5003)", "UPDATE album_place SET id_galaxy = 9 - id_galaxy")
    after = derive("INSERT INTO collection_items SELECT * FROM kept")

    assert not any(row["is_new"] for row in after.values())
    assert {row["id_galaxy"] for row in before.values()} == {None, 6, 7, 8}
    assert all(after[id_]["id_galaxy"] == row["id_galaxy"] for id_, row in before.items())


@pytest.mark.parametrize("qty", [0, 1, 2, 5])
def test_a_small_collection_is_one_galaxy_without_a_name(records, derive, query, qty):
    records(*((3000 + i, [100 + i], ["Bop"], [50]) for i in range(max(qty, 1))))
    places = derive("DROP TABLE album_place", *(["DELETE FROM collection_items"] if not qty else []))

    assert [row["id_galaxy"] for row in places.values()] == [1] * qty
    assert query("SELECT names_artist, names_style FROM galaxy WHERE id_group IS NULL") == [([], [])] * min(qty, 1)
    assert query("SELECT * FROM galaxy_line") == []
    assert derive() == places


def test_a_part_that_is_too_small_joins_another_as_a_whole(universe):
    # Two of twenty, and five that are tied a little to both: most to the second
    tied = blocks(20, 20, 5)
    tied[40, 0] = tied[0, 40] = 0.2
    tied[41:44, 20] = tied[20, 41:44] = 0.2
    parts = universe.join_small(np.repeat([0, 1, 2], [20, 20, 5]), tied, least=8)

    assert parts.tolist() == [0] * 20 + [1] * 25
    # Without any tie it is loose, and also then as a whole
    assert universe.join_small(np.repeat([0, 1], [20, 5]), blocks(20, 5), least=8).tolist() == [0] * 20 + [-1] * 5


def test_a_band_in_a_large_galaxy_stays_in_one_group_and_is_no_outsider(universe):
    tied = blocks(40, 40, 5, between=0.01)
    albums = np.arange(85)
    found, kept = universe.groups(tied, albums)
    band = found[80:]

    assert len(set(found[:40].tolist())) == len(set(found[40:80].tolist())) == len(set(band.tolist())) == 1
    assert set(range(80, 85)) <= kept
    # They have only each other in common, and the one with nobody is an outsider
    related = blocks(40, 1, 5) > 0
    assert universe.outsiders(list(range(46)), set(range(41, 46)), related) == {40}


def test_an_album_that_fits_nowhere_can_come_in_through_a_new_one(universe):
    # 3 is only tied to 4, and 4 to the first
    tied = blocks(3, 0, 1, 1, 1)
    tied[3, 4] = tied[4, 3] = tied[4, 0] = tied[0, 4] = 1

    assert universe.add_new(np.array([7, 7, 7, -1, -1, -1]), tied).tolist() == [7, 7, 7, 7, 7, -1]


def test_a_galaxy_keeps_the_number_of_the_one_it_shares_the_most_with(universe):
    last = np.array([4, 4, 4, 4, 2, 2, -1, -1])
    parts = np.array([0, 0, 0, 1, 1, 1, 2, -1])

    assert universe.keep_numbers(parts, last).tolist() == [4, 4, 4, 2, 2, 2, 5, -1]


def test_a_bundle_goes_from_the_album_that_has_half_of_the_ties(corners, derive, query):
    corners()
    # Album 3100 is release 3000. It shares a player with three albums of the second corner, and 3001 and 4004 share one between them
    places = derive(*(
        f"INSERT INTO release_credits (id_artist, name_artist, role, id_release) VALUES ({who}, 'Guest {who}', 'Drums', {on})"
        for who, records in {80: (3000, 4000, 4001, 4002), 81: (3001, 4004)}.items() for on in records
    ))
    lines = query("SELECT id_album, id_other, id_galaxy_1, id_galaxy_2, qty_ties, people FROM galaxy_line")

    two = tuple(sorted((places[3000]["id_galaxy"], places[4000]["id_galaxy"])))
    assert {row[:2] for row in lines} == {(3100, 4100), (3100, 4101), (3100, 4102)}
    assert {(row[2:4], row[4], tuple(row[5])) for row in lines} == {(two, 4, ("Guest 80",))}

    # With four others who share one, it is no longer half of them
    derive(*(
        f"INSERT INTO release_credits (id_artist, name_artist, role, id_release) VALUES ({90 + i}, 'Guest {90 + i}', 'Drums', {on})"
        for i in range(4) for on in (3004 + i, 4005 + i)
    ))
    assert query("SELECT * FROM galaxy_line") == []


def test_a_group_named_after_a_member_counts_as_that_member(records, app_dir, derive, query):
    records((3000, [100], ["Bop"], []), (3001, [101], ["Bop"], []))
    derive(
        "UPDATE artist SET name_artist = 'The Ann Lee Trio', is_group = 1 WHERE id_artist = 100",
        "INSERT INTO artist_members (id_artist, id_member, name_member) VALUES (100, 55, 'Ann Lee (2)')",
    )
    from app_explorer.discogs_extractor.albums import Albums

    albums = Albums(file_db=str(app_dir / "collection.db"))
    assert albums.leaders() == {albums.album_of[3000]: {55}, albums.album_of[3001]: {101}}
    assert albums.names[55] == "Ann Lee"
    assert 100 not in albums.players()[albums.album_of[3000]] and 101 in albums.players()[albums.album_of[3001]]
