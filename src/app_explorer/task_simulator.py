"""A made-up load, for working on the page that shows one."""

import random
import time

from app_explorer.discogs_extractor.progress import Progress

ARTISTS = ("Solar Array", "The Orbiters", "Cosmic Ray", "Radiant Bit", "Silent Harmonics")


class TaskSimulator:
    """Reports progress as a load does, without loading anything."""

    def __init__(self, progress: Progress, records: int = 40, pause: float = 0.5) -> None:
        """Initializes TaskSimulator.

        Args:
            progress (Progress): Where to report how far it is.
            records (int): The size of the made-up collection.
            pause (float): How long each part takes, in seconds.
        """
        self.progress = progress
        self.records = records
        self.pause = pause

    def start(self) -> dict:
        """Runs the made-up load.

        Returns:
            dict: How many records and artists it had.
        """
        self.progress.plan(**dict.fromkeys(("releases", "pictures", "albums"), len(ARTISTS)))
        self.progress.step("value")
        time.sleep(self.pause)
        self.progress.step("records")
        for number in range(1, self.records + 1):
            self.progress.record(number, self.records, f"Record {number}")
            artist, pages = random.choice(ARTISTS), random.randint(1, 4)
            for page in range(1, pages + 1):
                self.progress.now(f"{artist}, releases, page {page} of {pages}")
                time.sleep(self.pause)
        for step in ("releases", "pictures", "albums"):
            self.progress.step(step)
            for number, artist in enumerate(ARTISTS, start=1):
                self.progress.artist(number, len(ARTISTS), artist)
                time.sleep(self.pause)
        self.progress.step("connections")
        self.progress.now("who played with whom")
        time.sleep(self.pause * 10)
        self.progress.step("wikidata")
        for number in range(1, 5):
            self.progress.artist(number, 4, "where your artists come from")
            time.sleep(self.pause * 2)
        return {"records": self.records, "artists": len(ARTISTS), "with_wikidata": True, "wikidata_missing": False}
