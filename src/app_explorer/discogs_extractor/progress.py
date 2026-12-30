"""How far a load is, for the page that shows it."""

import time
from collections import deque

# The time left follows from the last records, or lists of releases, as the first ones bring the most new artists
RECORDS_PACE = 50
# With fewer, one artist with many releases would decide it
RECORDS_MIN = 10


class Progress:
    """Keeps how far a load is, and reports each change to the page."""

    def __init__(self, task, continued: bool = False) -> None:
        """Initializes Progress.

        Args:
            task: The Celery task that loads.
            continued (bool): Whether it goes on with an earlier load.
        """
        self._task = task
        self._began = time.monotonic()
        self._began_record = None
        self._pace = deque(maxlen=RECORDS_PACE)
        self.state = {
            "step": "start",
            "continued": continued,
            "record": 0,
            "total": 0,
            "artist": 0,
            "artists": 0,
            "now": "",
            "waiting": False,
            "seconds_left": None,
        }

    def step(self, name: str) -> None:
        """Begins a step.

        Args:
            name (str): `value`, `records`, `releases`, `pictures`, `albums` or `connections`.
        """
        self._end_record()
        # A record says nothing about how long a list of releases takes
        self._pace.clear()
        self._report(step=name, now="", seconds_left=None)

    def record(self, number: int, total: int, title: str) -> None:
        """Begins the next record.

        Args:
            number (int): Its place in the collection, from 1.
            total (int): The number of records in the collection.
            title (str): Its title.
        """
        left = self._begin(number, total)
        self._report(record=number, total=total, now=title, seconds_left=left)

    def artist(self, number: int, total: int, name: str) -> None:
        """Begins the next artist whose releases are fetched, person whose picture is, or album.

        Args:
            number (int): Its place among them, from 1.
            total (int): How many of them this load does.
            name (str): Its name.
        """
        left = self._begin(number, total)
        self._report(artist=number, artists=total, now=name, seconds_left=left)

    def skip_record(self) -> None:
        """Leaves this record out of the pace, as it says nothing about the ones to come."""
        self._began_record = None

    def now(self, text: str) -> None:
        """Says what is being done at this moment.

        Args:
            text (str): What, such as the name of an artist.
        """
        self._report(now=text)

    def wait(self, waiting: bool) -> None:
        """Says whether Discogs does not answer for the moment.

        Args:
            waiting (bool): False once it answers again.
        """
        # The next records will not take that long
        self.skip_record()
        self._report(waiting=waiting)

    def _begin(self, number: int, total: int) -> int | None:
        """Begins the next one, and gives the seconds left once that can be said."""
        self._end_record()
        self._began_record = time.monotonic()
        if len(self._pace) < RECORDS_MIN:
            return None
        return round(sum(self._pace) / len(self._pace) * max(total - number + 1, 0))

    def _end_record(self) -> None:
        if self._began_record is not None:
            self._pace.append(time.monotonic() - self._began_record)
            self._began_record = None

    def _report(self, **changes) -> None:
        self.state |= changes
        self.state["seconds_running"] = round(time.monotonic() - self._began)
        self._task.update_state(state="PROGRESS", meta=dict(self.state))
