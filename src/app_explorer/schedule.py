"""When a load starts by itself."""

import datetime as dt

DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
# Every month has these
DATES = range(1, 29)


def next_load(moment: str | None, now: dt.datetime) -> dt.datetime | None:
    """Gives the first time after now that a load starts by itself.

    Args:
        moment (str | None): The setting: a day of the week and a time, such as `sunday 03:00`, or
            a day of the month, such as `day 15 03:00`.
        now (dt.datetime): The time on the clock of the owner.

    Returns:
        dt.datetime | None: That time on the same clock, or None without a setting.

    Raises:
        ValueError: If the setting is something else than a day and a time.
    """
    if not moment or not moment.strip():
        return None
    try:
        *day, time = moment.lower().split()
        at = dt.datetime.strptime(time, "%H:%M").time()
        if day[:1] == ["day"]:
            _, date = day
            return _next_in_month(DATES.index(int(date)) + 1, at, now)
        [name] = day
        return _next_in_week(DAYS.index(name), at, now)
    except ValueError:
        raise ValueError(
            f"'{moment}' is not a day and a time, such as 'sunday 03:00', or 'day 15 03:00' with a day from 1 to 28"
        ) from None


def _next_in_week(weekday: int, at: dt.time, now: dt.datetime) -> dt.datetime:
    date = now.date() + dt.timedelta(days=(weekday - now.weekday()) % 7)
    planned = dt.datetime.combine(date, at)
    return planned if planned > now else planned + dt.timedelta(days=7)


def _next_in_month(date: int, at: dt.time, now: dt.datetime) -> dt.datetime:
    planned = dt.datetime.combine(now.date().replace(day=date), at)
    if planned > now:
        return planned
    # Some day of the next month, whatever the length of this one
    return (planned.replace(day=1) + dt.timedelta(days=32)).replace(day=date)
