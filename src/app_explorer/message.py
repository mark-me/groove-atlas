"""Tells the owner how a load ended, with a message through ntfy."""

import requests

from log_config import logging

logger = logging.getLogger(__name__)

# In seconds. Short, as the page that shows the load waits for it too
TIMEOUT = 5


def say_done(address: str | None, qty_records: int) -> None:
    """Says that the collection is loaded.

    Args:
        address (str | None): The address of the topic. Nothing is sent without one.
        qty_records (int): How many records there are.
    """
    records = "1 record" if qty_records == 1 else f"{qty_records:,} records"
    _send(address, f"Your collection is loaded: {records}.", tag="white_check_mark")


def say_stopped(address: str | None, record: int | None = None, total: int | None = None) -> None:
    """Says that a load has stopped, and waits for its owner.

    Args:
        address (str | None): The address of the topic. Nothing is sent without one.
        record (int | None): The record it stopped at, counted from 1. None when that is not known.
        total (int | None): How many records there are.
    """
    where = f" at record {record:,} of {total:,}" if record and total else ""
    text = f"Loading your collection has stopped{where}. Open the settings of the app to go on."
    _send(address, text, tag="warning")


def say_no_room(address: str | None) -> None:
    """Says that a load did not begin, as the disk is too full for it.

    Args:
        address (str | None): The address of the topic. Nothing is sent without one.
    """
    _send(address, "Your collection is not loaded: there is too little room on the disk. The settings of the app say how much it needs.", tag="warning")


def say_test(address: str | None) -> str | None:
    """Sends a message to try the address.

    Args:
        address (str | None): The address of the topic.

    Returns:
        str | None: What went wrong, without the address, or None when it was sent.
    """
    return _send(address, "This is a test. A message about a load will look like this.", tag="musical_note")


def _send(address: str | None, text: str, tag: str) -> str | None:
    """Sends a message, and goes on without it when that does not work.

    Anyone who knows a topic of the public ntfy can read it, so the text has no names, titles, keys
    or the address of the app.
    """
    if not address:
        return "there is no address"
    try:
        # Not on to another address: the message would get lost on the way there
        answer = requests.post(
            address,
            data=text.encode(),
            headers={"Title": "Groove Atlas", "Tags": tag},
            timeout=TIMEOUT,
            allow_redirects=False,
        )
        problem = None if answer.status_code == 200 else f"status {answer.status_code}"
    except Exception as e:
        # Not the error itself: it has the address, which is as good as a key
        problem = type(e).__name__
    if problem:
        logger.error(f"Cannot send a message: {problem}")
    return problem
