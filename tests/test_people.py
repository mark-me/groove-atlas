"""Tests for the people behind the records. Ann, artist 3, plays bass on a track of each of them."""

import re

import fake_discogs
import pytest

from db_operations import DBStorage


@pytest.fixture
def credit(app_dir):
    """Puts people on records: (artist, name, role, *records)."""

    def run(*rows, table="release_credits"):
        for id_artist, name, role, *records in rows:
            for id_release in records:
                DBStorage(str(app_dir / "collection.db")).execute_sql(
                    f"INSERT INTO {table} (id_artist, name_artist, role, id_release) "
                    f"VALUES ({id_artist}, '{name}', '{role}', {id_release})"
                )

    return run


@pytest.fixture
def change(app_dir):
    """Changes the database of the app, with one or more statements."""

    def run(*statements) -> None:
        for sql in statements:
            DBStorage(str(app_dir / "collection.db")).execute_sql(sql)

    return run


@pytest.fixture
def people(client):
    """The rows of the list: the address, the name, the number of records and the roles."""

    def run(**query) -> list:
        page = client.get("/people", query_string=query)
        assert page.status_code == 200
        return re.findall(
            r'<td><a href="([^"]+)">([^<]+)</a></td>\s*<td class="text-end">(\d+)</td>\s*<td>([^<]*)</td>', page.text
        )

    return run


def on_records(page: str) -> list:
    """The records in the part of an artist's page."""
    part = page.partition('id="on-records"')[2].partition('</section>')[0]
    return re.findall(r'href="/collection_item/(\d+)"', part)


def test_the_list_has_who_is_on_several_records_the_most_first(load, credit, people):
    load(12, 14, 17)
    credit((50, "Max (2)", "Drums [Brushes], Liner Notes", 12, 14, 17), (51, "Once", "Piano", 14))
    credit((50, "Max (2)", "Percussion", 12), table="release_track_artists")

    # Once per record; Ann is in Other Band, so record 12 does not count for her
    assert people() == [("/person/50", "Max", "3", "Drums, Percussion"), ("/person/3", "Ann O&#39;Neil", "2", "Bass")]


@pytest.mark.parametrize("role", ["Written-By", "Executive-Producer", "Liner Notes", "Assistant Engineer", "Product Manager"])
def test_who_did_not_make_the_music_is_not_there(load, credit, people, client, role):
    load(14, 17)
    credit((50, "Max", role, 14, 17), (0, "No link", "Drums", 14, 17), (194, "Various", "Drums", 14, 17))
    credit((355, "Unknown Artist", "Drums", 14, 17), (118760, "No Artist", "Drums", 14, 17))

    assert [name for _, name, *_ in people()] == ["Ann O&#39;Neil"]
    assert client.get("/person/50").status_code == 404
    record = client.get("/collection_item/14").text
    assert not [name for name in ("Max", "No link", "Unknown Artist", "No Artist") if name in record]
    assert {client.get(f"/person/{id_}").status_code for id_ in (0, 194, 355, 118760)} == {404}


@pytest.mark.parametrize(("role", "does"), [
    ("Mastered By", "Mastering"), ("Artwork", "Artwork"), ("Engineer, Mixed By", "Recording, Mixing"), ("Producer", "Production"),
    ("Assistant Producer", "Assistant Producer"),
])  # fmt: skip
def test_who_only_made_the_sound_or_the_look_has_a_page(load, credit, client, role, does):
    load(14, 17)
    credit((50, "Max (2)", role, 14, 17))

    page = client.get("/person/50").text

    assert opener(page).startswith("Behind the sound and the look of 2 of your albums Max ")
    assert [(id_, roles) for id_, roles, *_ in covers(page, "made")] == [(14, does), (17, does)]
    assert re.findall(r'<section id="([^"]+)"', page)[:2] == ["made", "labels"]
    # Only a producer counts as someone on the record
    assert ('id="together"' in page) == ("Producer" in role)
    # No empty face, as a load does not fetch their picture
    assert "default_artist.png" not in page


def test_an_album_is_in_one_part_of_a_page(load, credit, client):
    load(11, 12, 14, 17)
    credit((50, "Max", "Drums, Mixed By", 11), (50, "Max", "Producer", 11, 14), (50, "Max", "Design", 17), (3, "Ann", "Design", 12))

    page = client.get("/person/50").text

    assert "On 1 of your albums by others, and behind the sound and the look of 2 more" in opener(page)
    assert [(id_, roles) for id_, roles, *_ in covers(page, "by-others")] == [(11, "Drums, Producer, Mixing")]
    assert [(id_, roles) for id_, roles, *_ in covers(page, "made")] == [(14, "Production"), (17, "Design")]
    # Ann is in the group that made 12, so it stays with her group
    page = client.get("/person/3").text
    assert [(id_, roles) for id_, roles, *_ in covers(page, "own")] == [(11, "Bass, Guitar"), (12, "Bass, Design")] and not covers(page, "made")


def test_two_pressings_that_someone_worked_on_are_one_album(load, credit, client, monkeypatch):
    monkeypatch.setattr(fake_discogs, "MASTERS", {14: 900, 17: 900})
    load(14, 17)
    credit((50, "Max", "Mastered By", 14), (51, "Kim", "Lacquer Cut By", 17), (50, "Max", "Mixed By", 17))

    page = client.get("/person/50").text

    assert "of 1 of your albums" in opener(page)
    assert [roles for _, roles, *_ in covers(page, "made")] == ["Mastering, Mixing"]
    assert 'id="labels"' not in page  # One album says nothing about whom someone works for
    # Also for who cut only the pressing that was added later, but a record names who made that pressing
    assert len(covers(client.get("/person/51").text, "made")) == 1
    assert "Kim" not in makers(client.get("/collection_item/14").text) and "Kim" in makers(client.get("/collection_item/17").text)


def makers(page: str) -> dict:
    """Who made the sound and the look of a record, each with the address and what they did."""
    part = page.partition('<section id="makers"')[2].partition("</section>")[0]
    return {name: (link, does) for link, name, does in re.findall(r'<a href="([^"]+)">([^<]+)</a><span>([^<]+)</span>', part)}


def test_a_record_names_who_made_its_sound_and_its_look(load, credit, client):
    load(11, 14)
    credit((50, "Max", "Producer", 11), (51, "Kim", "Drums, Mixed By", 11), (52, "Nat", "Written-By", 11))

    page = client.get("/collection_item/11").text

    # In the order of the work. Ann only plays, and Nat only wrote
    assert list(makers(page).items()) == [
        ("Max", ("/person/50", "Production")), ("Kim", ("/person/51", "Mixing")), ("Bob", ("/person/4", "Artwork")),
    ]  # fmt: skip
    playing = page.partition('id="people"')[2].partition("</section>")[0]
    assert "Kim" in playing and "Max" not in playing
    assert client.get("/person/4").status_code == 200
    assert 'id="makers"' not in client.get("/collection_item/14").text


def test_an_artist_has_the_work_on_albums_of_others_on_their_page(load, credit, client):
    load(13, 14, 16, 17)
    credit((3, "Ann", "Mixed By", 14), (5, "Solo", "Producer", 16), (5, "Solo", "Design", 14))

    page = client.get("/artist/5").text
    part = page.partition('id="made"')[2].partition("</section>")[0]

    # Not the design of their own album
    assert re.findall(r'href="/collection_item/(\d+)"', part) == ["16"] and "Production" in part
    # Ann plays on 14, so it is not here
    assert 'id="made"' not in client.get("/artist/3").text


def test_work_on_the_sound_and_the_look_ties_nobody(load, credit, client, app_dir):
    load(11, 12, 14, 17)
    credit((50, "Max", "Drums", 11, 12, 14, 17), (51, "Kim", "Drums", 11, 12, 14, 17))
    before = [client.get(address).text for address in ("/people", "/scenes", "/connections")]
    page = client.get("/person/50").text

    credit((60, "Rudy", "Mastered By, Mixed By", 11, 12, 14, 17), (61, "Reid", "Design", 11, 12, 14, 17))

    assert [client.get(address).text for address in ("/people", "/scenes", "/connections")] == before
    assert together(client.get("/person/50").text) == together(page) != []
    assert together(client.get("/person/60").text) == []
    # Nor is anyone of them among those that the load ties
    from app_explorer.roles import on_the_record

    assert not on_the_record("Mastered By, Mixed By") and not on_the_record("Design")


def test_home_finds_who_is_on_two_albums(load, credit, client):
    load(13, 14, 17)
    credit(
        (60, "Rudy (3)", "Mastered By", 14, 17), (61, "Rudy Once", "Design", 14), (62, "Rudy Drums", "Drums", 14, 17),
        (63, "Rudy Writer", "Written-By", 14, 17),
    )  # fmt: skip

    def found(text):
        part = client.get("/home_search", query_string={"q": text}).text.partition('id="found-people"')[2].partition("</section>")[0]
        return re.findall(r'href="([^"]+)">([^<]+?) <span[^>]*>(\d+ albums?)<', part)

    assert found("rudy") == [("/person/60", "Rudy", "2 albums"), ("/person/62", "Rudy Drums", "2 albums")]
    # The number is not part of the name, and who has a page as an artist is among the artists
    assert found("(3)") == [] and found("ann") == [] and found("' OR 1=1 --") == []


def covers(page: str, part: str) -> list:
    """The covers in a part of someone's page: the record, what they did, the title, and the rest below it."""
    part = page.partition(f'<section id="{part}"')[2].partition("</section>")[0]
    found = re.findall(
        r'href="/collection_item/(\d+)"><img [^>]*><span class="person-role">([^<]+)</span> ([^<]+)</a>\s*<span>(.*?)</span>', part, re.S
    )
    return [(int(id_), roles, title, re.sub(r"<[^>]+>", "", below)) for id_, roles, title, below in found]


def together(page: str) -> list:
    part = page.partition('<section id="together"')[2].partition("</section>")[0]
    return re.findall(r'<a href="([^"]+)"><img [^>]*>([^<]+)</a>(\d+) albums? together', part)


def opener(page: str) -> str:
    part = page.partition('<div class="opener-who">')[2].partition("</div>")[0]
    return " ".join(re.sub(r"<[^>]+>", " ", part).split()).replace(" ,", ",")


def test_a_page_has_the_records_and_what_someone_did_on_each(load, credit, client):
    load(12, 14, 17)
    credit((3, "Ann", "Producer", 14))

    page = client.get("/person/3").text

    assert "On 2 of your albums by others" in page
    assert [(id_, roles) for id_, roles, *_ in covers(page, "by-others")] == [(14, "Bass, Producer"), (17, "Bass")]
    assert "Various" in covers(page, "by-others")[1][3] and 'href="/artist/5"' in page
    assert [(id_, roles) for id_, roles, *_ in covers(page, "own")] == [(12, "Bass")]
    assert "<h2>With their own group</h2>" in page


def test_a_page_has_every_record_and_role_that_counts(load, credit, client):
    load(11, 12, 13, 14, 16, 17)
    credit((50, "Max", "Drums, Liner Notes", 11, 12, 14), (50, "Max", "Vocals", 14, 16), (50, "Max", "Design", 17))

    page = client.get("/person/50").text

    assert {id_: roles for id_, roles, *_ in covers(page, "by-others")} == {11: "Drums", 12: "Drums", 14: "Drums, Vocals", 16: "Vocals"}


def test_the_top_says_what_someone_mostly_does_and_when(load, credit, change, client):
    load(11, 12, 14, 17)
    credit((50, "Max", "Drums", 11, 12, 14, 17), (50, "Max", "MC", 11, 12, 14), (50, "Max", "Lead Vocals", 11, 12), (50, "Max", "Piano", 17))
    change("DELETE FROM artist_masters", *(f"UPDATE collection_items SET year_released = {year} WHERE id_release = {id_}"
                                           for id_, year in ((11, 1984), (12, 1961), (14, 0), (17, 1970))))

    page = client.get("/person/50").text

    assert opener(page) == "On 4 of your albums by others Max Mostly drums, MC and lead vocals. Between 1961 and 1984."
    # By year, and the one without a year last
    assert [id_ for id_, *_ in covers(page, "by-others")] == [12, 17, 11, 14]
    assert "0" not in covers(page, "by-others")[-1][3] and not covers(page, "by-others")[-1][3].endswith(", ")


def test_the_groups_someone_is_also_in_are_those_with_a_record(load, change, client):
    load(12, 14, 17)
    change("INSERT INTO artist_groups (id_artist, id_group, name_group) VALUES (3, 999, 'Not Here')")

    page = client.get("/person/3").text

    assert "Also in Other Band, of whom you have 1 album." in opener(page)
    assert "Not Here" not in page


def test_often_together_with_is_who_is_on_the_most_of_the_same_records(load, credit, client):
    load(11, 12, 14, 17)
    credit(
        (50, "Max", "Drums", 11, 12, 14), (60, "Three", "Piano", 11, 12, 14), (61, "Two (3)", "Flute", 11, 14, 17),
        (62, "Once", "Harp", 11, 17), (63, "Sleeve", "Design", 11, 12, 14), (0, "No link", "Drums", 11, 12, 14),
    )
    credit((60, "Three", "Organ", 11), table="release_track_artists")

    found = together(client.get("/person/50").text)

    # Ann is on all of them, her own records included
    assert found == [("/person/3", "Ann O&#39;Neil", "3"), ("/person/60", "Three", "3"), ("/person/61", "Two", "2")]
    assert ("/person/50", "Max", "3") in together(client.get("/person/3").text)

    credit(*((1000 + i, f"Player {i}", "Drums", 11, 12, 14) for i in range(8)))
    assert len(together(client.get("/person/50").text)) == 6


def test_a_page_with_little_has_no_empty_parts(load, credit, change, client):
    load(14)
    credit((50, "Max", "Drums, Vocals", 14))
    change("DELETE FROM artist_masters", "UPDATE collection_items SET year_released = 0")

    page = client.get("/person/50").text

    assert opener(page) == "On 1 of your albums by others Max Drums and vocals."
    assert re.findall(r'<section id="([^"]+)"', page) == ["by-others"]
    assert "/static/images/default_artist.png" in page and "/connections?artist=50" not in page


def test_who_is_only_with_their_own_group_has_one_part(load, client):
    load(12)

    page = client.get("/person/3").text

    assert opener(page).startswith("On 1 of your albums Ann O&#39;Neil Bass.")
    assert re.findall(r'<section id="([^"]+)"', page) == ["own"]


def test_an_artist_of_the_collection_has_one_page(load, client, people):
    load(13, 14, 16, 17)  # Record 13 is by Ann, 16 by her other name

    assert people() == [("/artist/3", "Ann O&#39;Neil", "2", "Bass")]
    assert client.get("/person/3").location == "/artist/3"
    assert on_records(client.get("/artist/3").text) == ["14", "17"]
    assert "On your albums by others" not in client.get("/artist/5").text


def test_a_record_leads_to_its_people(load, client):
    load(11)

    page = client.get("/collection_item/11").text
    part = page.partition('id="people"')[2].partition("</section>")[0]

    # Bob made the artwork
    assert re.findall(r'<a href="([^"]+)">([^<]+)</a>', part) == [
        ("/person/3", "Ann O&#39;Neil"),
        ("/instrument/bass", "Bass"),
        ("/instrument/guitar", "Guitar"),
    ]
    assert client.get("/person/3").status_code == 200


def test_the_search_finds_part_of_a_name(load, credit, people, client):
    load(14, 17)
    credit((50, "Max", "Drums", 14, 17))

    assert [name for _, name, *_ in people(q="o'NEIL")] == ["Ann O&#39;Neil"]
    for text in ("nobody", "%", "' OR 1=1 --", ":x"):
        assert people(q=text) == []
    assert "in their name" in client.get("/people?q=nobody").text


def test_a_long_list_has_pages_that_keep_the_search(load, credit, people, client):
    load(14, 17)
    credit(*((1000 + i, f"Player {i:03}", "Drums", 14, 17) for i in range(120)))

    first = client.get("/people?q=player").text
    assert "Page 1 of 2" in first
    assert 'href="/people?page=2&amp;q=player"' in first
    both = people(q="player") + people(q="player", page=2)
    assert [name for _, name, *_ in both] == [f"Player {i:03}" for i in range(120)]
    for page in (0, 99, "x"):
        assert people(page=page)


def test_a_record_that_left_the_collection_does_not_count(load, app_dir, people, client):
    load(14, 17)
    DBStorage(str(app_dir / "collection.db")).execute_sql("DELETE FROM collection_items WHERE id_release = 17")

    assert people() == []
    assert "Nobody is on" in client.get("/people").text
    assert "On 1 of your albums" in client.get("/person/3").text


def others(client, text: str) -> dict:
    """Who a search finds besides those in the list: per name the link, None without one, and why."""
    part = client.get("/people", query_string={"q": text}).text.partition('<section id="others"')[2].partition("</section>")[0]
    found = {}
    for one in re.findall(r"<li>.*?<span>(.*?)</span></li>", part, re.S):
        link = re.search(r'href="([^"]+)"', one)
        name, why = re.fullmatch(r"\s*<(?:a|b)[^>]*>([^<]+)</(?:a|b)>(.*)", one, re.S).groups()
        found[name] = (link and link[1], " ".join(why.split()))
    return found


@pytest.mark.parametrize(("name", "link", "why"), [
    ("Solo", "/artist/5", "is on 1 album of yours, which is their own or by a group of theirs."),
    ("Once", "/person/51", "is on 1 album of yours by someone else, and the list is about 2 or more."),
    ("Both", "/person/52", "is on 2 albums of yours: 1 of their own or their groups, 1 by someone else."),
    ("Writer", None, "is on 2 albums of yours, only for work that does not count here, such as writing."),
    ("Desk", "/person/54", "is on 2 albums of yours, for the sound or the look."),
])
def test_a_search_says_why_someone_is_not_in_the_list(load, credit, change, client, name, link, why):
    load(12, 14, 17)
    credit((51, "Once", "Piano", 14), (52, "Both (3)", "Drums", 12, 14), (53, "Writer", "Written-By", 14, 17), (54, "Desk", "Mixed By", 14, 17))
    change("INSERT INTO artist_members (id_artist, id_member, name_member) VALUES (2, 52, 'Both (3)')")

    assert others(client, name) == {name: (link, why)}


def test_who_is_in_the_list_comes_first_and_not_again(load, credit, client, people):
    load(12, 14, 17)
    credit((50, "Max Often", "Drums", 14, 17), (51, "Max Once", "Piano", 14))

    assert [name for _, name, *_ in people(q="max")] == ["Max Often"] and list(others(client, "max")) == ["Max Once"]
    assert others(client, "") == {} and "Nobody" not in client.get("/people?q=max+once").text
    assert "Nobody on your records has “zzz” in their name." in client.get("/people?q=zzz").text


def test_a_search_has_ten_of_the_others_at_most(load, credit, client):
    load(12, 14)
    credit(*((100 + i, f"Player {i:02}", "Drums", 14) for i in range(12)), (99, "Player on two", "Written-By", 12, 14))

    assert list(others(client, "player")) == ["Player on two", *(f"Player {i:02}" for i in range(9))]
    assert "The first 10 of 13. Type more to find fewer." in client.get("/people?q=player").text
