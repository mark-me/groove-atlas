"""How far a load is, for the page that shows it."""

import time
from collections import deque

# The time left follows from the last records, or lists of releases, as the first ones bring the most new artists
RECORDS_PACE = 50
# With fewer, one artist with many releases would decide it
RECORDS_MIN = 10
# The steps that count for how far a load is, in their order, with about how many seconds one record,
# list, picture or album takes. Measured in a load of 1,483 records; the connections are one, and a
# guess, and so is a question to Wikidata. Once a step has done enough of them itself, its own pace counts
SECONDS = {"records": 4, "releases": 40, "pictures": 2, "albums": 2, "connections": 30, "wikidata": 5}
# So many questions a load has for Wikidata, until it knows: that is after the records
QUESTIONS = 10


class Progress:
    """Keeps how far a load is, and reports each change to the page."""

    def __init__(self, task, continued: bool = False, with_wikidata: bool = False) -> None:
        """Initializes Progress.

        Args:
            task: The Celery task that loads.
            continued (bool): Whether it goes on with an earlier load.
            with_wikidata (bool): Whether it asks Wikidata about the artists, which is then the last step.
        """
        self._task = task
        self._began = time.monotonic()
        self._began_record = None
        self._pace = deque(maxlen=RECORDS_PACE)
        # How many each step does, how many of those are done, and the seconds each that was timed took
        self._totals = dict.fromkeys(SECONDS, 0) | {"connections": 1, "wikidata": QUESTIONS if with_wikidata else 0}
        self._done = dict.fromkeys(SECONDS, 0)
        self._timed = {step: [] for step in SECONDS}
        self.state = {
            "step": "start",
            "continued": continued,
            "with_wikidata": with_wikidata,
            "record": 0,
            "total": 0,
            "artist": 0,
            "artists": 0,
            "now": "",
            "waiting": False,
            "seconds_left": None,
            "share": 0,
        }

    def plan(self, **totals: int) -> None:
        """Says how much the steps after the records will do at most, so the load counts them from the start.

        Args:
            **totals (int): How many, by the name of the step.
        """
        self._totals |= totals

    def step(self, name: str) -> None:
        """Begins a step.

        Args:
            name (str): `value`, `records`, `releases`, `pictures`, `albums`, `connections` or `wikidata`.
        """
        self._end_record()
        # What comes before is over, also a step that had nothing to do
        steps = list(SECONDS)
        for before in steps[: steps.index(name)] if name in SECONDS else ():
            self._done[before] = self._totals[before]
        # A record says nothing about how long a list of releases takes
        self._pace.clear()
        self.state["step"] = name
        # Nor does the count of the step before say anything about this one
        self._report(artist=0, artists=0, now="", seconds_left=self._seconds_left())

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
        """Begins the next artist whose releases are fetched, person whose picture is, album, or question to Wikidata.

        Args:
            number (int): Its place among them, from 1.
            total (int): How many of them this load does.
            name (str): Its name, or what the question is about.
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
        """Begins the next one, and gives the seconds left in the whole load once that can be said."""
        self._end_record()
        self._began_record = time.monotonic()
        step = self.state["step"]
        self._totals[step] = total
        self._done[step] = min(number - 1, total)
        return self._seconds_left()

    def _seconds_left(self) -> int | None:
        """The rest of this step at the pace of the last ones, and the steps after it at the usual pace."""
        step = self.state["step"]
        if step not in SECONDS:
            return None
        if len(self._pace) >= RECORDS_MIN:
            pace = sum(self._pace) / len(self._pace)
        elif step == "records":
            # In a first load a record takes many times as long as in a later one
            return None
        else:
            pace = SECONDS[step]
        steps = list(SECONDS)
        later = sum(self._totals[name] * SECONDS[name] for name in steps[steps.index(step) + 1 :])
        return round((self._totals[step] - self._done[step]) * pace + later)

    def _share(self) -> float:
        """Which part of the load is done, from 0 to 1, by how long everything takes."""
        done = total = 0
        for step, usual in SECONDS.items():
            timed = self._timed[step]
            pace = sum(timed) / len(timed) if len(timed) >= RECORDS_MIN else usual
            done += self._done[step] * pace
            total += self._totals[step] * pace
        # What is still to come can turn out to take longer, but the page does not go back
        return max(self.state["share"], round(done / total, 4))

    def _end_record(self) -> None:
        if self._began_record is not None:
            seconds = time.monotonic() - self._began_record
            self._pace.append(seconds)
            if self.state["step"] in SECONDS:
                self._timed[self.state["step"]].append(seconds)
            self._began_record = None

    def _report(self, **changes) -> None:
        self.state |= changes
        self.state["share"] = self._share()
        self.state["seconds_running"] = round(time.monotonic() - self._began)
        self._task.update_state(state="PROGRESS", meta=dict(self.state))
