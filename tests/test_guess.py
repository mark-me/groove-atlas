"""Tests for the game with the covers and the players of the collection."""

import html
import re
import sys

import pytest

from db_operations import DBStorage


@pytest.fixture
def ask(app_dir):
    from app_explorer.analytics import guess

    return lambda kind, number=0, **asked: guess(str(app_dir / "collection.db"), kind, 5, number, **asked)


@pytest.fixture
def execute(app_dir):
    return lambda sql: DBStorage(str(app_dir / "collection.db")).execute_sql(sql)


@pytest.fixture
def shelf(records, execute):
    """Loads records: an id, its artists, its year, and who plays on it."""

    def run(*rows: tuple) -> None:
        records(*[(id_release, by, ["Rock"], on) for id_release, by, _, on in rows])
        for table in ("artist_masters", "artist_members", "artist_groups", "release_track_artists"):
            execute(f"DELETE FROM {table}")
        for id_release, _, year, _ in rows:
            execute(f"UPDATE collection_items SET year_released = {year}, url_cover = 'https://pictures.example/{id_release}.jpg' WHERE id_release = {id_release}")
            execute(f"UPDATE release SET year = {year} WHERE id_release = {id_release}")

    return run


# Six artists, of whom 501 has two records. 601 plays for 501 and 502, and the others on one each
ROWS = (
    (10, [501], 1970, [601, 611, 612]), (11, [502], 1972, [601, 613, 614]), (12, [503], 1974, [615]), (13, [504], 1976, [616]),
    (14, [505], 1999, []), (15, [501], 1971, [601, 617]), (16, [506], 1975, []),
)  # fmt: skip


def test_a_cover_has_one_right_answer_and_four_artists(shelf, ask):
    shelf(*ROWS)

    for number in range(40):
        question = ask("cover", number, answer=0)
        [record] = question["records"]
        options = question["options"]
        assert len(options) == 4 == len({option["by"] for option in options})
        assert [i for i, option in enumerate(options) if option["name"] == record["title"]] == [question["right"]]
        # The one from 1999 is from another time, and only has others to choose from
        if record["id_release"] != 14:
            assert "Record 14" not in {option["name"] for option in options}


def test_without_enough_of_that_time_the_others_are_from_another(shelf, ask):
    shelf(*[(10 + i, [501 + i], 1950 + 20 * i, []) for i in range(4)])

    assert all(len(ask("cover", number)["options"]) == 4 for number in range(4))


def test_a_record_by_nobody_in_particular_is_not_in_it(shelf, ask):
    shelf(*ROWS, (17, [194], 1973, [618]))

    for number in range(20):
        question = ask("cover", number)
        assert "Record 17" not in {option["name"] for option in question["options"]} | {question["records"][0]["title"]}


def test_a_group_named_after_someone_is_no_other_artist(shelf, ask, execute):
    shelf(*[(10 + i, [501 + i], 1970, []) for i in range(4)])
    assert ask("cover")
    execute("UPDATE artist SET name_artist = 'The Player 501 Quintet', is_group = 1 WHERE id_artist = 502")
    execute("INSERT INTO artist_members (id_artist, id_member, name_member) VALUES (502, 501, 'Player 501')")

    assert ask("cover") is None


def test_the_best_known_covers_are_in_it(shelf, ask, execute, monkeypatch):
    monkeypatch.setattr(sys.modules["app_explorer.analytics.guess"], "QTY_COVERS", 2)
    shelf(*ROWS)
    execute("UPDATE release_stats SET qty_has = id_release")
    # Without a cover there is nothing to see
    execute("UPDATE collection_items SET url_cover = NULL, url_thumbnail = NULL WHERE id_release = 16")

    assert {ask("cover", number)["records"][0]["id_release"] for number in range(6)} == {14, 15}


def test_only_the_right_one_plays_on_both(shelf, ask):
    shelf(*ROWS)
    on = {id_release: set(who) for id_release, _, _, who in ROWS}

    for game in range(10):
        question = ask("both", game, answer=0)
        one, other = (record["id_release"] for record in question["records"])
        people = [option["id_artist"] for option in question["options"]]
        assert len(people) == 4 == len(set(people))
        assert [id_ for id_ in people if id_ in on[one] & on[other]] == [601] == [people[question["right"]]]
        assert all(id_ in on[one] ^ on[other] for id_ in people if id_ != 601)
        # Not two by the same artist
        assert {one, other} != {10, 15}


def test_the_answer_says_what_each_of_the_four_plays(shelf, client, ask, execute):
    shelf(*ROWS)
    execute("UPDATE release_credits SET role = 'Tenor Saxophone, Saxophone' WHERE id_artist = 601")
    execute("UPDATE release_credits SET role = 'Lead Vocals, Organ [Hammond B-3]' WHERE id_artist IN (611, 617)")
    # Of this it is not known what it is
    execute("UPDATE release_credits SET role = 'Performer' WHERE id_artist IN (613, 614)")

    question = ask("both", answer=0)
    titles = {record["id_release"]: record["title"] for record in question["records"]}
    plays = {601: "plays tenor saxophone on both", 612: "plays drums on Record 10"}
    plays |= {611: "sings and plays Hammond organ on Record 10", 617: "sings and plays Hammond organ on Record 15", 613: "plays on Record 11", 614: "plays on Record 11"}
    assert len(titles) == 2
    assert all(option["did"] == plays[option["id_artist"]] for option in question["options"])

    page = " ".join(client.get("/guess?kind=both&game=5&answer=0").text.split())
    assert "</a> plays tenor saxophone on both." in page and "<span>Plays on Record 11</span>" in page
    # Before the answer it would give it away
    assert {option["did"] for option in ask("both")["options"]} == {None}
    assert "on both." not in client.get("/guess?kind=both&game=5").text


def test_who_plays_something_else_on_the_other_record(shelf, ask, execute):
    shelf(*ROWS)
    execute("UPDATE release_credits SET role = 'Piano' WHERE id_artist = 601 AND id_release = 11")

    def did() -> str:
        question = ask("both", answer=0)
        return question["options"][question["right"]]["did"]

    parts = set(did().split(", and "))
    assert "plays piano on Record 11" in parts and len(parts) == 2 and any(part.startswith("plays drums on Record 1") for part in parts)

    # Some titles at Discogs end in a space, which would be before the full stop
    execute("UPDATE collection_items SET title = title || ' '")
    assert parts == set(did().split(", and "))

    # Two records by one title are told apart by their artist
    execute("UPDATE collection_items SET title = 'Live' WHERE id_release IN (10, 11, 15)")
    assert "plays piano on the one by Player 502" in did()


@pytest.mark.parametrize(
    "names, words",
    [
        ((), "plays"),
        (("Vocals",), "sings"),
        (("Backing Vocals", "Vocals"), "sings"),
        (("Backing Vocals", "Piano"), "sings backing vocals and plays piano"),
        (("Saxophone", "Alto Saxophone", "Flute"), "plays alto saxophone and flute"),
        (("Piano", "Electric Piano"), "plays electric piano and piano"),
        (("Drums", "Piano", "Flute", "Tuba", "Guitar"), "plays drums, flute, guitar and more"),
    ],
)
def test_what_someone_does_in_words(app_dir, names, words):
    import app_explorer  # noqa: F401

    assert sys.modules["app_explorer.analytics.guess"]._doing(set(names)) == words


def test_an_artist_or_a_member_is_no_answer(shelf, ask, execute):
    shelf(*ROWS)
    # 601 is in the band 502, so plays on no two records by others
    execute("INSERT INTO artist_members (id_artist, id_member, name_member) VALUES (502, 601, 'Player 601')")

    question = ask("both")

    # Then there is only the other kind
    assert question["kinds"] == ["cover"] and question["kind"] == "cover"


def test_no_question_comes_back_before_all_have_been_there(shelf, ask):
    shelf(*ROWS)

    seen = [ask("cover", number)["records"][0]["id_release"] for number in range(14)]
    assert sorted(seen[:7]) == [row[0] for row in ROWS] == sorted(seen[7:])


def test_the_points_are_those_of_the_step(shelf, ask):
    shelf(*ROWS)
    right = ask("cover", answer=0)["right"]
    wrong = (right + 1) % 4

    assert [ask("cover", step=step, answer=right, points=10)["points"] for step in range(4)] == [14, 13, 12, 11]
    assert ask("cover", answer=wrong, points=10)["points"] == ask("cover", points=10)["points"] == 10
    assert [ask("cover", step=step)["has_sharper"] for step in range(4)] == [True, True, True, False]
    assert ask("both", answer=ask("both", answer=0)["right"])["points"] == 1


def test_the_page_does_not_give_the_answer_away(shelf, client, ask):
    shelf(*ROWS)

    for kind in ("cover", "both"):
        before = client.get(f"/guess?kind={kind}&game=5").text
        part = before.partition('<div id="guess">')[2].partition("</section>")[0]
        options = ask(kind)["options"]
        # Each is there once, and no link leads to a record or a person
        assert [part.count(f"<b>{option['name']}</b>") for option in options] == [1] * 4
        assert "/collection_item/" not in part and "/person/" not in part and "right" not in part
        assert ask(kind)["right"] is None
    cover = client.get("/guess?game=5").text
    assert 'alt="A blurred cover"' in cover and "is-step-0" in cover


def test_a_game_goes_on_by_its_links(shelf, client, ask):
    shelf(*ROWS)

    def link(page: str, id_: str) -> str:
        return html.unescape(re.search(rf'id="{id_}" href="([^"#]*)#guess"', page)[1])

    page = client.get(link(client.get("/guess?game=5").text, "guess-sharper")).text
    assert "Now worth 3 points." in page and "is-step-1" in page
    right = ask("cover", answer=0)["right"]
    page = client.get(link(page, f"guess-option-{right}")).text
    assert "Right, 3 points." in " ".join(page.split()) and "Your answer, and right" in page and "is-sharp" in page
    assert "3 points after 1 question." in page and "guess-sharper" not in page
    page = client.get(link(page, "guess-next")).text
    assert "3 points after 1 question." in page and "is-step-0" in page

    wrong = client.get(f"/guess?game=5&answer={(right + 1) % 4}").text
    assert "This is the one" in wrong and ">Your answer<" in wrong and "0 points after 1 question." in wrong


@pytest.mark.parametrize("asked", ["game=-3&number=-1", "step=99", "answer=9", "kind=other", "game=x&number=x&points=-5", "number=999999999"])
def test_an_address_that_nobody_gave_still_has_a_question(shelf, client, asked):
    shelf(*ROWS)

    page = client.get(f"/guess?{asked}")
    assert page.status_code == 200 and 'id="guess-option-3"' in page.text


def test_each_visit_is_another_game(shelf, client):
    shelf(*ROWS)

    assert len({re.search(r"game=(\d+)", client.get("/guess").text)[1] for _ in range(5)}) > 1


def test_with_three_artists_there_is_no_game(shelf, client):
    shelf(*ROWS[:3])

    page = client.get("/guess").text
    assert "The game needs records by four artists or more." in page and 'id="guess"' not in page


def test_records_by_several_artists_do_not_hide_that_there_are_four(shelf, ask):
    # The first one is by three of the four, so counting from there finds two
    shelf((10, [501, 502, 503], 1970, []), (11, [501], 1970, []), (12, [502], 1970, []), (13, [503], 1970, []), (14, [504], 1970, []))

    seen = {ask("cover", number)["records"][0]["id_release"] for number in range(4)}
    # That one has only one other to choose from, and is no question
    assert seen == {11, 12, 13, 14}
    assert all(len(ask("cover", number)["options"]) == 4 for number in range(20))


def test_two_records_by_one_title_are_not_both_in_it(shelf, ask, execute):
    shelf(*[(10 + i, [501 + i], 1970, []) for i in range(5)])
    execute("UPDATE collection_items SET title = 'Greatest Hits' WHERE id_release IN (10, 11)")

    for number in range(10):
        names = [option["name"] for option in ask("cover", number)["options"]]
        assert len(names) == 4 == len(set(names))


def test_more_records_by_one_title_than_there_are_answers(shelf, ask, execute):
    shelf(*[(10 + i, [501], 1970, []) for i in range(6)], (20, [502], 1970, []), (21, [503], 1970, []), (22, [504], 1970, []))
    execute("UPDATE collection_items SET title = 'Greatest Hits' WHERE id_release IN (10, 11, 12, 13, 14, 20)")

    # Only the last one by 501 can be with 20, which has the title of the others
    twenty = [question for number in range(20) if (question := ask("cover", number))["records"][0]["id_release"] == 20]
    assert twenty
    assert all(len(question["options"]) == 4 for question in twenty)


def test_artists_who_nearly_all_share_records_do_not_keep_a_page_waiting(shelf, ask, monkeypatch):
    shelf(*ROWS)
    assert ask("cover")
    guess = sys.modules["app_explorer.analytics.guess"]
    play = guess.Play.__new__(guess.Play)
    # Each album is by one of three and someone else, so there are never four without one in common
    play.by = {i: {i % 3, 1000 + i} for i in range(900)}
    play.records = {i: {"title": str(i)} for i in play.by}
    tried = []
    monkeypatch.setattr(guess, "_title", lambda record: tried.append(1) or record["title"])

    assert play._others(0, play.by) == []
    assert len(tried) < 20_000


def test_a_game_goes_on_while_a_load_puts_others_in_place(shelf, ask, monkeypatch):
    shelf(*ROWS)
    assert ask("cover")
    # A question comes from what was read with the game, and not from what is there by then
    with monkeypatch.context() as patch:
        patch.setattr(sys.modules["app_explorer.analytics.guess"], "records_of", lambda file_db: {})
        assert ask("cover") and ask("both")

    shelf(*[(30 + i, [501 + i], 1970, []) for i in range(5)])
    for number in range(10):
        question = ask("cover", number)
        assert question["records"][0]["id_release"] >= 30
        assert len(question["options"]) == 4
