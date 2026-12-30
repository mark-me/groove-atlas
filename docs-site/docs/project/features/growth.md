---
icon: lucide/sprout
---

# How the collection grew

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.11.0](../roadmap.md#v0110) | Planned | [#223](https://github.com/mark-me/groove-atlas/issues/223) | [Your collection as a universe](universe.md) · [Through the years](through-the-years.md) |

## Why

**Figures** says how many records came in each year, not which. So it does not show that someone who began with rock has been buying mostly jazz since.

## What you see

The universe gets a button **Through the years**. It puts a slider below the picture, with a step for each year. The stars you had by then are lit, those that came in that year are coral, and the rest is dim. **Play** goes through the years by itself. Each galaxy has its number of albums, and how many are new.

Above it is what changed the most since the start, such as "Around Miles Davis & Chet Baker went from 8% to 19%". A year in which one galaxy got clearly more than in other years says so.

## Rules

- **When an album came** is the day its first record was added at Discogs.
- **The start**: who enters a whole collection does so on a few days, and the dates then say nothing about when a record was bought. A day with twenty or more records is one of those. Everything up to the last of them is **At the start**, as one step.
- **A large purchase later on** is no start: a day like that counts as bought when it is more than a year after the last one, and half of the collection was there already.
- **What changed** compares the start with all that came after it, from five percent points on.
- **A year stands out** when a galaxy got five albums or more, and clearly more than its part of all years after the start. With chance alone that happens once in five collections.
- **With fewer than thirty albums, or less than a year, after the start** there is no button.
- **The galaxies are those of now.** An album is where it is today, as the app does not keep how it was divided before.
- **What you sold** is not in it, as Discogs does not list it any more. The page says so.
- **The year is in the address**, and a list has the numbers of each year and galaxy, with links to the records in [Figures](through-the-years.md).
- **Who asked for less motion** has no **Play**: the slider goes step by step.

## Not included

Months, the price of what was bought, and what the collection was like before a record was sold.

## Open questions

None.

## Done when

- [ ] Days on which a collection was entered count as its start, and a large purchase later on does not, checked by a test
- [ ] With too little after the start there is nothing to choose, checked by a test
- [ ] The numbers agree with those of the universe and of **Figures**
- [ ] Who asked for less motion can step through the years without anything moving
- [ ] It works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [ ] The guides and the screenshots show it

## How it works {#how}

This part goes to the developer guide when it is built.

| Tried on 1,483 records | |
| ---------------------- | --- |
| With a date | all |
| Added on days with twenty or more | 490 |
| The start | the first five years, with 723 of the 1,383 albums in a galaxy |
| What changed | Two galaxies of jazz went from 15% to 40% together, and two of rock from 35% to 11% |
| Years that stand out | 2 of 6, where chance gives 0.2 |

Comparing a year with the whole collection does not work: after a change like that every year stands out, also with the dates shuffled. That is why `grew_most` takes the years after the start only.

### The code {#code}

Tested in the trial, for `src/app_explorer/analytics/growth.py`. The tests go to `tests/test_growth.py`, with the functions imported in a fixture that uses `app_dir`: without it an import of the app waits for Redis.

??? example "growth.py"

    ```python
    """How the collection grew: when each album came, and which galaxy grew when."""

    from collections import Counter
    from datetime import date

    # So many records on one day are entered, not bought
    ENTERED = 20
    # A day like that comes on its own when it is this long after the last, and after half of the collection
    APART = 365
    # With fewer albums or years than this after the start there is nothing to show
    ALBUMS, YEARS = 30, 1
    # How far above the usual a galaxy has to be to stand out, in standard deviations
    CLEAR = 2.5


    def entered_until(days: list) -> date | None:
        """Until when the collection was being entered, so the dates say nothing about when it came.

        Args:
            days (list): The day each record was added.

        Returns:
            date | None: The last day of entering, or None when that never happened.
        """
        count, before, last = Counter(days), 0, None
        for day in sorted(count):
            is_near = last is not None and (day - last).days <= APART
            if count[day] >= ENTERED and (is_near or before < len(days) / 2):
                last = day
            before += count[day]
        return last


    def periods(added: dict, galaxy: dict, until: date | None) -> list:
        """How many albums each galaxy got per year. The first period is what was there at the start.

        Args:
            added (dict): Per album the day its first record was added.
            galaxy (dict): Per album its galaxy, without the loose ones.
            until (date | None): What `entered_until` found.

        Returns:
            list: Each with its `year`, None for the start, and the number per galaxy, `new`. Empty when
                too little came after the start.
        """
        later = {a: day for a, day in added.items() if until is None or day > until}
        if len(later) < ALBUMS or (max(later.values()) - min(later.values())).days < YEARS * 365:
            return []
        found = {None: Counter()} if until else {}
        found |= {year: Counter() for year in range(min(later.values()).year, max(later.values()).year + 1)}
        for album, part in galaxy.items():
            found[later[album].year if album in later else None][part] += 1
        return [{"year": year, "new": new} for year, new in found.items()]


    def grew_most(new: Counter, whole: Counter) -> int | None:
        """The galaxy that got more in a year than in the others, or None when nothing stands out.

        Args:
            new (Counter): The number per galaxy in a period.
            whole (Counter): The number per galaxy in all years together, without the start.
        """
        qty, total = sum(new.values()), sum(whole.values())
        if not qty:
            return None
        more = {g: n - qty * whole[g] / total for g, n in new.items()}
        best = max(more, key=lambda g: (more[g], -g))
        # Well above what chance gives, and not on two or three albums
        if new[best] < 5 or more[best] < CLEAR * (qty * whole[best] / total) ** 0.5:
            return None
        return best


    def turned(found: list, least: int = 5) -> list:
        """Which galaxies got a larger or smaller part of what came after the start than they had in it.

        Args:
            found (list): What `periods` found.
            least (int): From how many percent points on.

        Returns:
            list: The galaxy, with its percentage at the start and after it, the largest gain first.
        """
        if not found or found[0]["year"] is not None:
            return []
        start, later = found[0]["new"], sum((p["new"] for p in found[1:]), Counter())
        if not start or not later:
            return []
        parts = [
            (g, round(100 * start[g] / sum(start.values())), round(100 * later[g] / sum(later.values())))
            for g in sorted(start | later)
        ]
        return sorted((p for p in parts if abs(p[2] - p[1]) >= least), key=lambda p: (p[1] - p[2], p[0]))
    ```

??? example "test_growth.py"

    ```python
    from collections import Counter
    from datetime import date, timedelta

    # entered_until, grew_most, periods, turned of app_explorer.analytics.growth


    DAY = date(2020, 1, 1)


    def after(*days: int) -> list:
        return [DAY + timedelta(days=n) for n in days]


    def test_days_with_many_records_are_entering_until_the_last_one():
        assert entered_until(after(*[0] * 25, 3, *[40] * 30, 50)) == DAY + timedelta(days=40)
        assert entered_until(after(*range(60))) is None
        assert entered_until([]) is None


    def test_many_records_at_once_later_on_were_bought():
        bought = [*[0] * 25, *range(100, 200), *[900] * 25]

        assert entered_until(after(*bought)) == DAY


    def test_a_period_has_the_albums_of_its_year_and_the_first_those_of_the_start():
        added = dict(enumerate(after(*[0] * 20, *range(10, 810, 10))))

        found = periods(added, dict.fromkeys(added, 4) | {99: 5}, DAY)

        assert [p["year"] for p in found] == [None, 2020, 2021, 2022]
        assert found[0]["new"] == {4: 20} and sum(sum(p["new"].values()) for p in found) == 100


    def test_with_too_little_after_the_start_there_are_no_periods():
        assert periods(dict(enumerate(after(*[0] * 20, *range(1, 60)))), {}, DAY) == []
        assert periods({}, {}, None) == []


    def test_a_galaxy_stands_out_only_when_it_is_clear():
        whole = Counter({1: 50, 2: 50})

        assert grew_most(Counter({1: 19, 2: 1}), whole) == 1
        assert grew_most(Counter({1: 11, 2: 9}), whole) is None
        assert grew_most(Counter({1: 4}), Counter({1: 4, 2: 96})) is None
        assert grew_most(Counter(), whole) is None


    def test_what_turned_is_the_start_next_to_all_after_it():
        found = [{"year": None, "new": Counter({1: 8, 2: 2})}, {"year": 2021, "new": Counter({1: 1, 2: 4})}, {"year": 2022, "new": Counter({2: 5})}]

        assert turned(found) == [(2, 20, 90), (1, 80, 10)]
        assert turned(found[1:]) == [] and turned([]) == []
    ```

### Building it {#build}

One pull request, after the universe is on the first page. Nothing in the load changes: `date_added` is in `collection_items`, and `album_place` has the galaxies.

- `growth.py` runs with the first page, and its answer is kept with it until the database changes, as `home.py` does. `entered_until` takes the day of every copy, `periods` the first day of each album.
- Each star gets the number of its step as `data-step`, and one script sets the classes. The places of the stars do not change.
- `grew_most` takes the sum of all periods but the first as `whole`.
