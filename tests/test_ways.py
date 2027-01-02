"""Tests for the ways of the explorer: where they lead, and the sentence of each with what ties the two records."""

import fake_discogs
import pytest

from db_operations import DBStorage

pytestmark = pytest.mark.usefixtures("apart")


@pytest.fixture
def lists(monkeypatch):
    """Says what the artists are on, besides their own records: by the id of the artist, each the star, the album and the role."""

    def say(given: dict) -> None:
        rows = {
            artist: [fake_discogs._by_solo(id_album, f"Album {id_album}", role=role, artist=name, has=10) for name, id_album, role in albums]
            for artist, albums in given.items()
        }
        monkeypatch.setattr(fake_discogs, "LISTS", rows)
        monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", rows.get(5, []))

    return say


@pytest.fixture
def ways(app_dir):
    """Opens the database at each question: a load puts another in its place."""
    from app_explorer.analytics.ways import Ways

    class Asked:
        def __getattr__(self, name: str):
            return getattr(Ways(str(app_dir / "collection.db")), name)

        def __call__(self, *album, **more) -> list:
            return self.from_album(self.album(*album), **more)

    return Asked()


def by_kind(found: list, kind: str) -> list:
    return [way for way in found if way["kind"] == kind]


@pytest.fixture
def words(web):
    """The sentence of a tie."""
    from app_explorer.analytics.reasons import in_words

    def say(who: str, *did: str, by: tuple = ("Miles Davis", "Karen Dalton"), **more) -> str:
        return in_words({"kind": "person", "who": who, "did": list(did), "by": list(by)} | more)

    return say


@pytest.mark.parametrize(
    ("did", "sentence"),
    [
        (("Bass", "Bass"), "Ann plays bass on records by Miles Davis and by Karen Dalton"),
        (("Bass Clarinet", "Tenor Saxophone"), "Ann plays bass clarinet on a record by Miles Davis, and tenor saxophone on one by Karen Dalton"),
        (("Trumpet", "made"), "Ann plays trumpet on a record by Miles Davis. This one is their own"),
        (("made", "Trumpet"), "Ann plays trumpet on a record by Karen Dalton"),
        (("Hammond Organ", "credit"), "Ann plays Hammond organ on a record by Miles Davis, and is named on one by Karen Dalton"),
        (("Human Beatbox", "Jew's Harp"), "Ann does the beatbox on a record by Miles Davis, and plays Jew's harp on one by Karen Dalton"),
        # What they play is known of one only
        (("plays", "Bass"), "Ann is on records by Miles Davis and by Karen Dalton"),
        (("plays", "Vocals"), "Ann is on records by Miles Davis and by Karen Dalton"),
        (("plays", "plays"), "Ann plays on records by Miles Davis and by Karen Dalton"),
        (("Vocals", "Backing Vocals"), "Ann sings on a record by Miles Davis, and sings backing vocals on one by Karen Dalton"),
        (("producer", "track"), "Ann produced a record by Miles Davis, and has a track on one by Karen Dalton"),
        (("wrote", "mix"), "Ann wrote a song on a record by Miles Davis, and mixed one by Karen Dalton"),
        (("credit", "remix"), "Ann is named on a record by Miles Davis, and has a remix on one by Karen Dalton"),
    ],
)
def test_each_thing_someone_does_has_its_sentence(words, did, sentence):
    assert words("Ann", *did) == sentence


def test_a_group_has_a_plural_when_its_name_has(words):
    assert words("The Hollies", "track", "track") == "The Hollies have a track on records by Miles Davis and by Karen Dalton"
    assert words("The Boss", "track", "track").startswith("The Boss has")
    assert words("Gil Evans", "track", "track").startswith("Gil Evans has")
    assert words("Gene Vincent & His Blue Caps", "track", "track").startswith("Gene Vincent & His Blue Caps have")
    assert words("The Dave Brubeck Quartet", "track", "track").startswith("The Dave Brubeck Quartet has")


@pytest.mark.parametrize(
    ("did", "known_for", "sentence"),
    [
        (("credit", "credit"), "wrote", "Ann, who wrote songs on your records, is also named on one by Karen Dalton"),
        (("made", "credit"), "Guitar", "Ann, who plays guitar on your records, is also named on one by Karen Dalton"),
        (("credit", "made"), "Vocals", "Ann, who sings on your records, is also named on one by Miles Davis. This one is their own"),
        (("made", "credit"), "producer", "Ann, who produced records of yours, is also named on one by Karen Dalton"),
        (("made", "credit"), None, "Ann is named on a record by Karen Dalton"),
        (("credit", "credit"), None, "Ann is named on records by Miles Davis and by Karen Dalton"),
        # Of a record of yours it is known what they did there
        (("Bass", "credit"), "Bass", "Ann plays bass on a record by Miles Davis, and is named on one by Karen Dalton"),
    ],
)
def test_what_someone_did_on_your_records_is_not_said_of_the_other_one(words, did, known_for, sentence):
    assert words("Ann", *did, known_for=known_for) == sentence


@pytest.mark.parametrize(
    ("did", "there", "is_group", "sentence"),
    [
        ("wrote", ("Misty", 1), False, "Ann wrote “Misty”, which is on this record"),
        ("wrote", ("Misty", 3), False, "Ann wrote “Misty” and 2 more on this record"),
        ("wrote", (None, 0), False, "Ann wrote a song on this record"),
        ("Guitar", ("Misty", 1), False, "Ann plays guitar on “Misty”, which is on this record"),
        ("Guitar", (None, 0), False, "Ann plays guitar on this record"),
        ("producer", ("Misty", 2), False, "Ann produced “Misty” and 1 more on this record"),
        ("wrote", ("Misty", 1), True, "“Misty” by Ann is on this record"),
        ("wrote", ("Misty", 2), True, "“Misty” and 1 more by Ann are on this record"),
    ],
)
def test_after_landing_it_says_what_they_did_there(words, did, there, is_group, sentence):
    assert words("Ann", "credit", did, there=dict(zip(("title", "qty"), there, strict=True)), is_group=is_group) == sentence


@pytest.mark.parametrize(
    ("did", "sentence"),
    [
        (("made", "wrote"), "A song by Sebadoh is on a record by Karen Dalton"),
        (("wrote", "made"), "A song by Sebadoh is on a record by Miles Davis. This one is their own"),
        (("wrote", "wrote"), "Songs by Sebadoh are on records by Miles Davis and by Karen Dalton"),
        (("track", "wrote"), "Sebadoh has a track on a record by Miles Davis, and has a song on one by Karen Dalton"),
    ],
)
def test_a_group_does_not_write_a_song_by_itself(words, did, sentence):
    assert words("Sebadoh", *did, is_group=True) == sentence


def test_a_name_can_say_that_it_is_a_group(web):
    from app_explorer.analytics.reasons import is_group

    groups = "The Hollies", "Gil Evans And His Orchestra", "The Dave Brubeck Quartet", "Smokey Robinson & The Miracles"
    assert all(is_group(name) for name in groups)
    assert not any(is_group(name) for name in ("Gil Evans", "The Boss", "Solo", "Han Solo", "Sebadoh", "Simon & Garfunkel"))


@pytest.mark.parametrize(
    ("roles", "did"),
    [
        ({"Written-By": 9, "Producer": 4, "Guitar": 1}, "Guitar"),
        ({"Guitar": 1, "Lead Vocals": 3}, "Vocals"),
        ({"Written-By": 9, "Producer": 4}, "producer"),
        ({"Written-By": 1, "Performer": 3}, "wrote"),
        ({"Performer": 1}, "plays"),
        ({"Photography By": 3}, None),
        ({}, None),
    ],
)
def test_playing_comes_before_producing_and_that_before_writing(web, roles, did):
    from app_explorer.analytics.credited import did_most

    assert did_most(roles) == did


def test_of_an_album_the_tracks_of_what_they_did_count(web):
    from app_explorer.analytics.credited import on_album

    assert on_album([("Written-By", "One"), ("Written-By", "Two"), ("Written-By", "One")]) == {"did": "wrote", "title": "One", "qty": 2}
    assert on_album([("Written-By", "One"), ("Guitar", "Two")]) == {"did": "Guitar", "title": "Two", "qty": 1}
    assert on_album([("Guitar", None), ("Guitar", "Two")]) == {"did": "Guitar", "title": None, "qty": 0}
    assert on_album([("Liner Notes", None)]) is on_album([]) is on_album(None) is None


def test_no_number_of_discogs_is_in_a_sentence(web):
    from app_explorer.analytics.reasons import in_words

    for kind, said in (("label", "the label Joker"), ("studio", "recorded at Joker")):
        assert in_words({"kind": kind, "name": "Joker (2)", "by": ["A", "B"]}).endswith(said)


def test_what_is_on_your_records_says_who_someone_is(records, ways, lists):
    lists({5: [("Dark 0", 300, "Appearance")]})
    records((21, [5], ["Rock"], [5]))
    (way,) = (way for way in ways("master", 121) if way["person"] == 5)

    assert way["tie"]["known_for"] == ways.known_for()[5] == "Drums" and way["tie"]["did"][1] == "credit"
    assert "Solo, who plays drums on your records, is also named on " in (way["hint"] or way["why"])
    assert "is_group" not in way["tie"]


def test_discogs_can_say_that_it_is_a_group(load, ways, lists, app_dir):
    lists({5: [("Dark 0", 300, "Appearance")]})
    load(14)
    DBStorage(str(app_dir / "collection.db")).execute_sql("INSERT INTO artist_members (id_artist, id_member, name_member) VALUES (5, 900, 'Ann')")

    assert [way["tie"]["is_group"] for way in ways("master", 114) if way["person"] == 5] == [True]


def test_of_a_record_by_many_only_the_first_is_named(words):
    assert words("Ann", "credit", "made", by=("A, B, C, D", "Ann")) == "Ann is named on a record by A and others. This one is their own"
    assert "by A, B, C. This" in words("Ann", "credit", "made", by=("A, B, C", "Ann"))


@pytest.mark.parametrize(
    ("one", "other", "sentence"),
    [
        ("Gil Evans", "Gil Evans And His Orchestra", "Gil Evans And His Orchestra is the group of Gil Evans"),
        ("The Bill Evans Trio", "Bill Evans", "The Bill Evans Trio is the group of Bill Evans"),
        ("Will Oldham", "Palace", "Will Oldham and Palace are two names of the same artist"),
        ("Palace", "Will Oldham", "Palace and Will Oldham are two names of the same artist"),
        ("Kristin Hersh", "Throwing Muses", "Kristin Hersh has been in Throwing Muses"),
        ("Throwing Muses", "Kristin Hersh", "Kristin Hersh has been in Throwing Muses"),
        ("Pixies", "The Breeders", "Kim Deal has been in both Pixies and The Breeders"),
        ("One", "Two", "Zoe and Ann have been in both One and Two"),
        ("One", "Three", "Zoe, Ann and 2 others have been in both One and Three"),
        ("Bill Evans", "Gil Evans", ""),
        ("Bill Evans", "Bill Evans And Jim Hall", ""),
    ],
)
def test_what_the_artists_are_to_each_other(web, one, other, sentence):
    from app_explorer.analytics.reasons import in_words, nearness

    members = {
        "throwing muses": {"Kristin Hersh"}, "pixies": {"Kim Deal", "Frank"}, "the breeders": {"Kim Deal"},
        "one": {"Ann", "Zoe", "Bob", "Cee"}, "two": {"Ann", "Zoe"}, "three": {"Ann", "Zoe", "Bob", "Cee"},
    }

    # Zoe is one of yours
    assert in_words(nearness(one, other, members, {"will oldham": {"Palace"}}, lambda name: (name != "Zoe",))) == sentence


def test_namesakes_are_not_the_same_person(web):
    from app_explorer.analytics.reasons import in_words, nearness

    members = {"duke": {"Bill Berry", "Sam (2)"}, "r.e.m.": {"Bill Berry (2)"}, "big star (3)": {"Sam (2)"}}

    def say(one: str, other: str) -> str:
        return in_words(nearness(one, other, members, {"palace (2)": {"Will (4)"}}, lambda name: (name,)))

    assert say("Duke", "R.E.M.") == ""
    assert say("Bill Berry", "R.E.M.") == "" and say("Bill Berry", "Duke") == "Bill Berry has been in Duke"
    # The number is never said
    assert say("Duke", "Big Star (3)") == "Sam has been in both Duke and Big Star"
    assert say("Palace (2)", "Will (4)") == "Palace and Will are two names of the same artist" and say("Palace", "Will") == ""


def test_a_star_of_yours_is_known_by_its_whole_name(load, ways, app_dir):
    load(11, 14)
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("UPDATE artist SET name_artist = 'Solo (2)' WHERE id_artist = 5")
    db.execute_sql("DELETE FROM artist_members")
    db.execute_sql("DELETE FROM artist_groups")
    db.execute_sql("INSERT INTO artist_groups (id_artist, name_group) VALUES (5, 'The Crew')")

    assert ways.near("Solo", "The Crew") == {"kind": "member", "by": ["Solo", "The Crew"]}
    # Who is no star of yours has no number, so of a group with one nothing is said
    db.execute_sql("UPDATE artist_groups SET name_group = 'The Crew (2)'")
    assert ways.near("Solo", "The Crew") is None


def test_what_the_artists_are_comes_first_and_who_is_on_both_second(web):
    from app_explorer.analytics.reasons import reasons

    near = {"kind": "member", "by": ["Kristin Hersh", "Throwing Muses"]}
    tie = {"kind": "person", "who": "David", "did": ["Drums", "Drums"], "by": ["Kristin Hersh", "Throwing Muses"]}

    assert reasons(near, tie) == {
        "why": "Kristin Hersh has been in Throwing Muses", "also": "David plays drums on records by Kristin Hersh and by Throwing Muses",
    }
    # It is about her already
    assert reasons(near, tie | {"who": "Kristin Hersh"})["also"] is None
    assert reasons(None, tie) == {"why": "David plays drums on records by Kristin Hersh and by Throwing Muses", "also": None}


def test_a_way_leads_to_an_album_by_someone_else_that_a_guest_is_on_too(load, ways, lists):
    lists({5: [("Dark One", 301, "Appearance"), ("Dark One", 302, "Appearance"), ("The Duo", 303, "Producer")]})
    load(11, 14)

    found = ways("master", 114)

    assert {way["name"] for way in found} == {"Dark One", "The Duo"}
    [way] = [way for way in found if way["name"] == "The Duo"]
    assert (way["type"], way["id_album"], way["is_yours"], way["is_own"]) == ("master", 303, True, False)
    assert way["why"] == "Solo produced a record by The Duo"


def test_a_guest_leads_to_their_own_music(load, ways, records):
    # 5 plays the drums on the record of 1
    records((21, [1], ["Rock"], [5]), (22, [5], ["Rock"], []))

    [home] = by_kind(ways("master", 121), "home")

    assert (home["name"], home["id_album"]) == ("Solo", 122)
    assert home["why"] == "Solo plays drums on a record by The Duo. This one is their own"


def test_a_song_a_studio_and_a_label_lead_to_another_record(records, ways, monkeypatch, app_dir):
    monkeypatch.setattr(fake_discogs, "COMPANIES", {21: [(70, "Sunset Sound", "Recorded At")], 25: [(70, "Sunset Sound", "Recorded At")], 24: [(70, "Sunset Sound", "Mixed At")]})
    # A name of a whole company says nothing
    monkeypatch.setattr(fake_discogs, "LABELS", {21: [(80, "Sire", "1"), (83, "Universal Music Group International", "1")], 23: [(80, "Sire", "2"), (83, "Universal Music Group International", "2")], 25: [(81, "A", "1")], 24: [(82, "Not On Label", "3")]})
    records((21, [1], ["Rock"], []), (23, [5], ["Rock"], []), (24, [7], ["Rock"], []), (25, [4], ["Rock"], []))
    here = ways.album("master", 121)
    DBStorage(str(app_dir / "collection.db")).execute_sql("DELETE FROM song_track")

    shared = {(row["kind"], row["name_shared"], row["id_album"]) for row in ways.shared(here)}
    found = {way["kind"]: way["also"] or way["why"] for again in range(20) for way in ways.from_album(here, again=again) if way["kind"] in ("studio", "label")}

    assert shared == {("studio", "Sunset Sound", 125), ("label", "Sire", 123)}
    assert found == {"studio": "The Duo and Bob both recorded at Sunset Sound", "label": "The Duo and Solo both have a record on the label Sire"}


@pytest.mark.parametrize(
    ("is_known", "sentence"),
    [(("true", "true"), "The Duo and Solo both recorded the song “My Song”"), (("true", "false"), "The Duo and Solo both have a track called “My Song”")],
)
def test_a_title_is_only_the_same_song_when_the_writer_is(records, ways, app_dir, is_known, sentence):
    records((21, [1], ["Rock"], []), (22, [5], ["Rock"], []))
    db = DBStorage(str(app_dir / "collection.db"))
    for table in ("song", "song_track"):
        db.execute_sql(f"DELETE FROM {table}")
    db.execute_sql("INSERT INTO song (id_song, key, words, title) VALUES (1, 'my-song', 'my song', 'My Song')")
    for id_release, known in zip((21, 22), is_known, strict=True):
        db.execute_sql(f"INSERT INTO song_track (id_song, id_release, place, is_known, is_shown) VALUES (1, {id_release}, 0, {known}, true)")

    assert [way["why"] for way in by_kind(ways("master", 121), "song")] == [sentence]


@pytest.fixture
def sing(records, app_dir):
    """Loads records, each of an artist with these songs, in the order of the record: by the release, the artist and the songs."""

    def say(given: dict) -> None:
        records(*((id_release, [artist], ["Rock"], []) for id_release, (artist, _) in given.items()))
        db = DBStorage(str(app_dir / "collection.db"))
        for table in ("song", "song_track"):
            db.execute_sql(f"DELETE FROM {table}")
        names = sorted({name for _, songs in given.values() for name in songs})
        for nth, name in enumerate(names):
            db.execute_sql(f"INSERT INTO song (id_song, key, words, title) VALUES ({nth}, 'key-{name.lower()}', '{name.lower()}', '{name}')")
        for id_release, (_, songs) in given.items():
            for place, name in enumerate(songs):
                db.execute_sql(f"INSERT INTO song_track (id_song, id_release, place, is_known, is_shown) VALUES ({names.index(name)}, {id_release}, {place}, true, true)")

    return say


def test_all_songs_that_others_have_too_are_there_in_the_order_of_the_record(sing, ways):
    sing({21: (1, ["Zebra", "Alone", "Apple"]), 22: (5, ["Apple", "Zebra"]), 23: (4, ["Zebra"]), 24: (1, ["Alone"])})
    here = ways.album("master", 121)

    songs = ways.songs(here, ways.shared(here))

    # "Alone" is on another album by the same artist only
    assert [(song["name"], song["key"], [one["name"] for one in song["artists"]], song["qty_more"]) for song in songs] == [
        ("Zebra", "key-zebra", ["Bob", "Solo"], 0), ("Apple", "key-apple", ["Solo"], 0),
    ]
    assert songs[0]["artists"][1]["why"] == "The Duo and Solo both recorded the song “Zebra”"


def test_an_artist_with_more_albums_with_a_song_is_there_once(sing, ways, app_dir):
    sing({21: (1, ["Zebra"]), 22: (5, ["Zebra"]), 23: (5, ["Zebra"])})
    db = DBStorage(str(app_dir / "collection.db"))
    here = ways.album("master", 121)

    for most, other in ((122, 123), (123, 122)):
        db.execute_sql(f"UPDATE star_album SET qty_has = IF(id_album = {most}, 90, 10) WHERE id_album IN ({most}, {other})")
        assert [[one["id_album"] for one in song["artists"]] for song in ways.songs(here, ways.shared(here))] == [[most]]


def test_of_a_song_by_many_the_first_six_are_there(sing, ways):
    sing({21: (1, ["Zebra"])} | {30 + n: (40 + n, ["Zebra"]) for n in range(8)})
    here = ways.album("master", 121)

    (song,) = ways.songs(here, ways.shared(here))

    assert [one["name"] for one in song["artists"]] == [f"Player {40 + n}" for n in range(6)] and song["qty_more"] == 2


def test_the_five_ways_stay_as_they_are_with_all_songs_next_to_them(sing, ways):
    sing({21: (1, ["Zebra", "Apple"])} | {30 + n: (40 + n, ["Zebra", "Apple"]) for n in range(8)})
    here = ways.album("master", 121)
    shared = ways.shared(here)
    ways.songs(here, shared)

    for again in range(10):
        found = ways.from_album(here, [], again)
        assert ways.from_album(here, [], again, None, shared) == found
        # Still one by a song, and not where you were
        assert len(by_kind(found, "song")) == 1
        assert by_kind(ways.from_album(here, [found[0]["id_star"]], again), "song")[0]["id_star"] != found[0]["id_star"]


def test_an_unknown_signal_does_not_give_away_its_name(load, ways, lists):
    lists({5: [(f"Dark {n}", 300 + n, "Appearance") for n in range(9)]})
    load(14)

    [signal] = by_kind(ways("master", 114), "signal")

    assert signal["is_hidden"] and signal["hint"] == "Solo is named on a record there"
    assert signal["name"] not in signal["hint"] and signal["name"] in signal["why"]


def test_nobody_is_there_twice_nor_where_you_are_or_were(load, ways, lists):
    lists({5: [(f"Dark {n % 9}", 300 + n, "Appearance") for n in range(60)]})
    load(14)
    here = ways.album("master", 114)

    for again in range(10):
        found = [way["id_star"] for way in ways.from_album(here, again=again)]
        assert len(found) == len(set(found)) == 5 and here["id_star"] not in found
        others = [way["id_star"] for way in ways.from_album(here, found, again=again)]
        # Nine others in all, of whom five were there lately
        assert len(others) == 4 and not set(others) & set(found)


def test_the_same_page_has_the_same_ways_and_another_time_others(load, ways, lists):
    lists({5: [(f"Dark {n}", 300 + n, "Appearance") for n in range(60)]})
    load(14)
    first, again, other = (ways("master", 114, again=n) for n in (0, 0, 1))

    assert [way["id_album"] for way in first] == [way["id_album"] for way in again]
    assert [way["id_album"] for way in first] != [way["id_album"] for way in other]


def test_a_compilation_is_no_way(load, ways, lists, monkeypatch):
    # Ten of yours have a track on it
    everyone = range(21, 31)
    monkeypatch.setattr(fake_discogs, "ARTISTS", fake_discogs.ARTISTS | {i: (f"Artist {i}", [], [], [], 0) for i in everyone})
    monkeypatch.setattr(fake_discogs, "RELEASES", {i: (f"Record {i}", [i], ["Rock"], [], []) for i in everyone})
    lists({i: [("DJ", 301, "TrackAppearance")] for i in everyone})
    load(*everyone)

    assert ways("master", 121) == [] or all(way["name"] != "DJ" for way in ways("master", 121))
    # And nobody has a journey by it
    assert ways.leaves() == set()


def test_with_five_records_there_is_a_journey(load, ways, lists):
    lists({
        1: [("Dark A", 301, "Appearance"), ("Dark B", 302, "Appearance")], 2: [("Dark A", 303, "Producer")],
        5: [("Dark B", 304, "Appearance"), ("Dark C", 305, "Appearance")],
    })
    load(11, 12, 14, 15, 16)
    here, trip = ways.album("release", 11), []

    for _ in range(4):
        trip.append(here["id_star"])
        found = ways.from_album(here, trip)
        assert found, trip
        here = ways.album(found[0]["type"], found[0]["id_album"])


def test_who_has_nobody_on_another_record_has_no_journey(load, ways, lists, query):
    lists({5: [("Dark", 301, "Appearance")]})
    load(14, 16)
    stars = {name: id_star for id_star, name in query("SELECT id_star, name FROM star")}

    assert ways.leaves() == {stars["Solo"]}


def test_a_way_that_was_chosen_is_worked_out_again(load, ways, lists):
    lists({5: [("Dark One", 301, "Appearance"), ("Dark Two", 302, "Appearance")]})
    load(14)
    here = ways.album("master", 114)
    for way in ways.from_album(here):
        again = ways.tie(way["kind"], way["person"], way["at"], ways.album(way["type"], way["id_album"]))
        assert (again["why"], again["tie"]) == (way["why"], way["tie"])

    # What someone made up in the address ties nothing
    assert ways.tie("person", 3, here, ways.album("master", 301)) is None
    assert ways.tie("song", None, here, ways.album("master", 301)) is None


def test_a_choice_goes_only_to_who_you_have_or_only_to_the_others(load, ways, lists):
    # Solo is on records by others, and on one by The Duo, of whom you have another
    lists({5: [*((f"Dark {n}", 300 + n, "Appearance") for n in range(9)), ("The Duo", 320, "Appearance")]})
    load(11, 14)
    here = ways.album("master", 114)
    of = {only: [way for again in range(5) for way in ways.from_album(here, again=again, only=only)] for only in ("mine", "new")}

    assert of["mine"] and all(way["is_yours"] and not way["is_hidden"] for way in of["mine"])
    assert len(of["new"]) == 25 and not any(way["is_yours"] for way in of["new"])


def test_someone_on_hundreds_of_albums_does_not_hide_the_few_that_fit(load, ways, lists, monkeypatch):
    from app_explorer.analytics import ways as module

    # Two albums of each person are looked at, and Solo is on forty by others
    monkeypatch.setattr(module, "QTY_EACH", 2)
    lists({5: [*((f"Dark {n}", 300 + n, "Appearance") for n in range(40)), ("The Duo", 390, "Appearance")]})
    load(11, 14)
    here = ways.album("master", 114)

    for again in range(10):
        assert [way["name"] for way in ways.from_album(here, again=again, only="mine")] == ["The Duo"]
