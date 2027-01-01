"""The backups of the database: which there are, and which of them stay."""

import datetime as dt
import re
from dataclasses import dataclass
from pathlib import Path

from log_config import logging

logger = logging.getLogger(__name__)

# How the moment is written in the name of a backup
MOMENT = "%Y%m%d_%H%M%S"


@dataclass(frozen=True)
class Backup:
    """One backup.

    Attributes:
        file (Path): Where it is.
        at (dt.datetime): When it was made, by its name: copying a folder can change the date of a file.
        size (int): How large it is, in bytes.
    """

    file: Path
    at: dt.datetime
    size: int


class Backups:
    """The folder with backups. What does not have the name of one is not seen, so it is never removed."""

    def __init__(self, folder: str | Path, name: str) -> None:
        """Initializes Backups.

        Args:
            folder (str | Path): Where they are. It does not have to be there.
            name (str): The name of the database, with which that of each backup begins.
        """
        self.folder = Path(folder)
        self._name = name
        self._named = re.compile(rf"{re.escape(name)}_(\d{{8}}_\d{{6}})\.db")

    def path_at(self, moment: dt.datetime) -> Path:
        """Where the backup of a moment goes."""
        return self.folder / f"{self._name}_{moment.strftime(MOMENT)}.db"

    def all(self) -> list[Backup]:
        """The backups there are, the newest first."""
        try:
            files = list(self.folder.iterdir())
        except FileNotFoundError:
            return []
        found = [Backup(file, at, file.stat().st_size) for file in files if (at := self._moment_of(file)) and file.is_file()]
        return sorted(found, key=lambda backup: backup.at, reverse=True)

    def too_many(self, keep: int) -> list[Backup]:
        """Which ones can go.

        Of each day the first stays, which is how it was before all loads of that day. The newest of all stays too.

        Args:
            keep (int): Of how many days.
        """
        backups = self.all()
        # From new to old, so the first of a day is what is left of it
        of_day = {backup.at.date(): backup for backup in backups}
        stay = {*list(of_day.values())[:keep], *backups[:1]}
        return [backup for backup in backups if backup not in stay]

    def clean(self, keep: int) -> None:
        """Removes the ones that can go. One that cannot be removed stays, and the next load tries again.

        Args:
            keep (int): Of how many days a backup stays.
        """
        for backup in self.too_many(keep):
            try:
                backup.file.unlink()
                logger.info(f"Removed the backup {backup.file.name}")
            except OSError as e:
                logger.error(f"Cannot remove the backup {backup.file.name}: {e}")

    def _moment_of(self, file: Path) -> dt.datetime | None:
        named = self._named.fullmatch(file.name)
        try:
            return dt.datetime.strptime(named[1], MOMENT) if named else None
        except ValueError:
            # Digits that are no date, so the app did not give it this name
            return None
