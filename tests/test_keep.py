"""Tests for the answers that are kept until something they come from changes."""

from concurrent.futures import ThreadPoolExecutor

import pytest


@pytest.fixture
def keep(load, app_dir):
    from app_explorer.analytics.keep import keep

    load(11)
    return lambda make, *asked: keep("test", str(app_dir / "collection.db"), make, *asked)


def test_an_answer_is_worked_out_once(keep):
    asked = []
    for _ in range(3):
        assert keep(lambda: asked.append(1) or "answer", 1) == "answer"
    assert asked == [1]


def test_an_answer_of_before_and_after_a_load_is_worked_out_again(keep, load):
    answers = []

    def make() -> int:
        # A load puts another database in place while the first is worked out
        if not answers:
            load(11, 12)
        answers.append(len(answers))
        return answers[-1]

    assert keep(make, 2) == 1 == keep(make, 2)
    assert answers == [0, 1]


def test_many_at_once_and_more_than_are_kept(keep):
    with ThreadPoolExecutor(8) as pool:
        assert list(pool.map(lambda i: keep(lambda: i % 40, i % 40), range(400))) == [i % 40 for i in range(400)]

    # What is kept is not worked out again, also when many ask for it at once
    for i in range(4):
        keep(lambda i=i: i, "kept", i)
    made = []
    with ThreadPoolExecutor(8) as pool:
        assert list(pool.map(lambda i: keep(lambda: made.append(i), "kept", i % 4), range(100))) == [i % 4 for i in range(100)]
    assert not made
