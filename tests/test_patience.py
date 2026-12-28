"""Tests for a load when Discogs or the network fails for a moment."""

import json
from unittest.mock import Mock

import pytest
from requests.exceptions import ConnectionError, ReadTimeout


class Answers:
    """In place of the library that sends the requests: gives these answers, one by one."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.asked = []

    def __call__(self, **request):
        self.asked.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


class Answer:
    headers = {}

    def __init__(self, status: int, content: bytes = b'{"message": "no"}'):
        self.status_code, self.content = status, content


GOOD = Answer(200, json.dumps({"id": 1}).encode())


@pytest.fixture
def ask(app_dir, monkeypatch):
    """Asks Discogs as a load does; gives the answer, the requests and how long was waited."""
    from app_explorer.discogs_extractor import Discogs, patience

    def run(*answers, patient=True) -> tuple:
        waited = []
        requests = Answers(*answers)
        monkeypatch.setattr(patience.time, "sleep", waited.append)
        monkeypatch.setattr("discogs_client.fetchers.request", requests)
        client = Discogs("secrets.yml", "none.db", "key", "secret").client_discogs
        client.set_token("token", "secret")
        if patient:
            patience.be_patient(client)
        try:
            found = client._get("https://api.discogs.com/releases/1")
        except Exception as e:
            found = e
        return found, requests.asked, waited

    return run


@pytest.mark.parametrize("problem", [ConnectionError(), ReadTimeout(), Answer(502, b"<html>Bad gateway")])
def test_a_short_failure_is_tried_again(ask, problem):
    found, asked, waited = ask(problem, problem, GOOD)

    assert found == {"id": 1}
    assert waited == [5, 30]
    # Discogs may refuse a signature that it has seen before
    assert len({request["headers"]["Authorization"] for request in asked}) == 3


def test_a_connection_that_stays_away_ends_the_load(ask):
    found, asked, waited = ask(*[ConnectionError()] * 6)

    assert isinstance(found, ConnectionError)
    assert len(asked) == 6
    assert 10 * 60 < sum(waited) < 20 * 60


def test_an_error_that_stays_is_given_up_soon_and_a_no_at_once(ask):
    from discogs_client.exceptions import HTTPError

    found, asked, _ = ask(*[Answer(500)] * 3)
    assert isinstance(found, HTTPError) and len(asked) == 3

    found, asked, waited = ask(Answer(404))
    assert isinstance(found, HTTPError) and len(asked) == 1 and waited == []


def test_an_error_after_lost_connections_is_tried_again(ask):
    found, _, waited = ask(ConnectionError(), ConnectionError(), Answer(503), GOOD)

    assert found == {"id": 1}
    assert waited == [5, 30, 5]


def test_a_page_does_not_wait_and_nothing_waits_without_an_end(ask):
    found, asked, waited = ask(ConnectionError(), patient=False)

    assert isinstance(found, ConnectionError) and waited == []
    assert asked[0]["timeout"] == (5, 15)
    assert ask(GOOD)[1][0]["timeout"] == (10, 60)


def test_a_load_is_patient(load, monkeypatch):
    from app_explorer.discogs_extractor import discogs

    patient = []
    monkeypatch.setattr(discogs, "be_patient", lambda client, on_wait: patient.append(client))

    load(11)

    assert len(patient) == 1


def test_the_page_hears_that_discogs_does_not_answer(app_dir, monkeypatch):
    from app_explorer.discogs_extractor import patience

    told = []
    fetcher = Mock(fetch=Mock(side_effect=[ConnectionError(), (b"", 502), (b"{}", 200), (b"{}", 200)]))
    monkeypatch.setattr(patience.time, "sleep", lambda seconds: None)
    patient = patience.PatientFetcher(fetcher, told.append)

    for _ in range(2):
        assert patient.fetch(None, "GET", "https://api.discogs.com/releases/1") == (b"{}", 200)

    assert told == [True, True, False]
