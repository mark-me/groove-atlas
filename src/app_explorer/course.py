"""The artist that the owner has set a course to in the explorer, in course.yml next to the database, and that of the guests in course-guests.yml."""

from app_explorer.choices import ChoicesError, of_each

REMARK = "# The course of the explorer: the star it goes to. Take the line out to drop it.\n"


class CourseError(ChoicesError):
    """The file cannot be used. The text says why."""


def _is_course(one) -> bool:
    return isinstance(one, dict) and all(type(one.get(name)) is int for name in ("star", "since")) and type(one.get("jumps", 0)) is int


def _check(courses: list) -> list:
    if not (isinstance(courses, list) and len(courses) <= 1 and all(_is_course(one) for one in courses)):
        raise CourseError("The file has to be a list with one line, that has a number as its star and as the stops there were since.")
    return [one | {"name": str(one.get("name") or "?")} for one in courses]


_files = of_each("course", REMARK, _check, CourseError)


def load_course(file_db: str, guests: bool) -> dict | None:
    """The course, None without one.

    Args:
        file_db (str): The database that the file is next to.
        guests (bool): Whether it is that of the guests, and not that of the owner.

    Returns:
        dict | None: The `star` it goes to with its `name`, how many stops the logbook had when it was set (`since`), and once you are there in how
            many `jumps` that was.

    Raises:
        CourseError: If the file cannot be used.
    """
    return next(iter(_files[guests].load(file_db)), None)


def set_course(file_db: str, guests: bool, star: dict | None, since: int = 0) -> None:
    """Sets a course in the place of the one there was.

    Args:
        file_db (str): The database that the file is next to.
        guests (bool): Whether it is that of the guests, and not that of the owner.
        star (dict | None): The `id_star` and the `name` of where it goes. None drops the course.
        since (int): How many stops the logbook has.

    Raises:
        CourseError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    with _files[guests].changing(file_db) as courses:
        courses[:] = [{"star": star["id_star"], "name": star["name"], "since": since}] if star else []


def follow(file_db: str, guests: bool, id_star: int, qty_stops: int) -> None:
    """Goes along with the logbook: at the star it leads to the course has its number of jumps, and who leaves that again has no course any more.

    Args:
        file_db (str): The database that the file is next to.
        guests (bool): Whether it is that of the guests, and not that of the owner.
        id_star (int): The star of the last stop.
        qty_stops (int): How many stops there are with that one.

    Raises:
        CourseError: If the file cannot be used. It is then as it was.
        OSError: If it cannot be written. It is then as it was.
    """
    course = load_course(file_db, guests)
    # Most stops change nothing, and then nothing is written
    if course is None or (course["star"] == id_star) == ("jumps" in course):
        return
    with _files[guests].changing(file_db) as courses:
        courses[:] = [course | {"jumps": max(0, qty_stops - course["since"])}] if course["star"] == id_star else []
