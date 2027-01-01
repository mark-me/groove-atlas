"""Keeps answers that take longer to work out than a page, until something they come from changes."""

import threading
from pathlib import Path

from app_explorer.hidden import hidden_file
from db_operations import opened_file

# So many answers of one kind, such as that of each choice someone goes through
MOST = 16
# So many times an answer is worked out when a load comes in between
TRIES = 2

# Per kind of answer: what it came from, and the answers by what was asked
_kept = {}
# One at a time changes those
_keeping = threading.Lock()


def keep(kind: str, file_db: str, make, *asked):
    """Gives the answer of before, or works it out.

    Args:
        kind (str): What the answer is of.
        file_db (str): The database it comes from.
        make: Works it out. Whoever gets the answer leaves it as it is.
        *asked: What else the answer depends on.

    Returns:
        What `make` gives.
    """
    found = None
    for _ in range(TRIES):
        state = _all_of(file_db)
        with _keeping:
            before, answers = _kept.get(kind, (None, {}))
            if before != state:
                answers = {}
                _kept[kind] = state, answers
            if asked in answers:
                return answers[asked]
        found = make()
        # When a load has put another database in place meanwhile, this can be of both
        if _all_of(file_db) == state:
            with _keeping:
                while len(answers) >= MOST:
                    answers.pop(next(iter(answers)))
                answers[asked] = found
            break
    return found


def is_kept(kind: str, file_db: str, *asked) -> bool:
    """Whether `keep` has an answer already, and need not work it out."""
    state, answers = _kept.get(kind, (None, {}))
    return asked in answers and state == _all_of(file_db)


def _all_of(file_db: str) -> tuple:
    """What an answer comes from. Also which database is open: right after a load that can be the one before, for as long as a page reads it."""
    return file_db, opened_file(file_db), _state(file_db)


def _state(file_db: str) -> tuple:
    """What tells whether something changed. A load puts a new database in its place."""
    files = (Path(file_db), Path(f"{file_db}.wal"), hidden_file(file_db))
    return tuple((s.st_ino, s.st_mtime_ns, s.st_size) if s else None for s in map(_about, files))


def _about(file: Path):
    try:
        return file.stat()
    except OSError:
        return None
