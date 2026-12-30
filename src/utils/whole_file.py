"""Writes a file as a whole, so nobody ever reads half of one."""

import os
from pathlib import Path


def write_whole(file: Path, text: str) -> None:
    """Writes the whole file or nothing, for the user that the app runs as alone.

    Args:
        file (Path): The file. What was in it is replaced.
        text (str): What to put in it.

    Raises:
        OSError: If it cannot be written. It is then as it was.
    """
    part = file.with_name(f"{file.name}.{os.getpid()}")
    try:
        with open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as opened:
            opened.write(text)
            opened.flush()
            # Before it gets its name, or a power cut could leave an empty file
            os.fsync(opened.fileno())
        os.replace(part, file)
    finally:
        part.unlink(missing_ok=True)
