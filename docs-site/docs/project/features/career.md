---
icon: lucide/route
---

# The career of an artist or a person

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.11.0](../roadmap.md#v0110) | Planned | [#222](https://github.com/mark-me/groove-atlas/issues/222) | [Your collection as a universe](universe.md) · [Scenes](scenes.md) · [Musicians as tracks on a tape](musicians-as-tracks.md) · [A new page for a person](person-page.md) |

## Why

The page of a person has their records by year. It does not say that a bass player went back and forth between singers and small jazz groups for thirty years.

## What you see

The page of an artist and that of a person get a part **Through the galaxies**: a track for each galaxy they are in, with a block for each album of yours they are on, at its year. So you see at once who stayed in one corner, who went from one to the next, and who went back and forth.

Pointing at a block says which album it is, and what they did on it. Choosing it opens the record. The name of a track opens that galaxy, with their albums lit up. Below the tracks are the [scenes](scenes.md) they belong to, with their years.

## Rules

- **Who has it**: someone on five or more albums with a year, with two or more of them in each of two galaxies. Everyone else has no such part.
- **The order** of the tracks is that of the middle year of their albums, so a move runs from the top left to the bottom right.
- **A galaxy with one album** has a track too, once there are two real ones.
- **Which albums count** is as in [the universe](universe.md): what they made, and where they play, sing, arrange, conduct or produce ([D5](../decisions.md#d5)). Albums with more than forty people do not count.
- **An album is there once**, at the earliest year that is known. One without a year is not on it, and the page says how many that are.
- **It is about your records.** The page says so: an empty stretch is one you have no album of, not one in which nothing was made.
- **It draws no conclusion**, such as "moved from this to that". In the trial that was right hardly more often than by chance.
- **After everything is divided again**, the tracks follow the new galaxies.

## Not included

Albums you do not have, the career of a band next to those of its members, and comparing two people.

## Open questions

None.

## Done when

- [ ] Each galaxy has a track, in the order of the years, checked by a test
- [ ] Who is on too few albums, or in one galaxy, has no such part on their page, checked by a test
- [ ] Every block leads to a record, and every track to its galaxy
- [ ] It works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [ ] The guides and the screenshots show it

## How it works {#how}

This part goes to the developer guide when it is built.

| Tried on 1,412 albums | |
| --------------------- | --- |
| People and artists with a career | 75, of whom 30 have a record of their own in the collection |
| In three galaxies or more | 29 |
| "Moved", as a sentence | 20, and 14 with the years shuffled. So it is not in the design |

[Musicians as tracks](musicians-as-tracks.md) has the picture already: `tape` in `analytics/tape.py` takes tracks with `credits` (an `id_release` and the `roles`) and gives each block its place. A galaxy takes the place of a musician. The name of a galaxy can be long: it is cut off after some thirty letters on a wide screen, and is above its track on a phone.

### The code {#code}

Tested in the trial, for `src/app_explorer/analytics/career.py`. The tests go to `tests/test_career.py`, with the functions imported in a fixture that uses `app_dir`: without it an import of the app waits for Redis.

??? example "career.py"

    ```python
    """A career: through which galaxies someone moved, and when."""

    from collections import defaultdict
    from statistics import median

    # Someone is on so many albums with a year, with so many of them in each of two galaxies
    ALBUMS, OF_EACH = 5, 2
    # An album with more people than this says little about one of them, as LINE_UP in alike.py
    LINE_UP = 40


    def career(albums: list, years: dict, galaxy: dict) -> list:
        """The galaxies someone was in, the earliest first.

        Args:
            albums (list): The albums someone is on.
            years (dict): Per album its year.
            galaxy (dict): Per album its galaxy, without the loose ones.

        Returns:
            list: Each with the `galaxy`, its `albums` by year, and the `middle` of their years. A galaxy
                with fewer than `OF_EACH` is in it too. Empty when there is too little to show.
        """
        found = defaultdict(list)
        for album in sorted(albums, key=lambda a: (years.get(a) or 0, a)):
            if years.get(album) and album in galaxy:
                found[galaxy[album]].append(album)
        if sum(map(len, found.values())) < ALBUMS or sum(len(on) >= OF_EACH for on in found.values()) < 2:
            return []
        steps = [{"galaxy": g, "albums": on, "middle": median(years[a] for a in on)} for g, on in found.items()]
        return sorted(steps, key=lambda s: (s["middle"], s["galaxy"]))
    ```

??? example "test_career.py"

    ```python
    # career of app_explorer.analytics.career


    def test_a_career_has_the_galaxies_in_the_order_of_their_years():
        years, galaxy = {0: 1970, 1: 1972, 2: 1955, 3: 1957, 4: 1959, 5: 1990}, {0: 8, 1: 8, 2: 3, 3: 3, 4: 3, 5: 9}

        found = career([5, 0, 1, 2, 3, 4], years, galaxy)

        assert [(step["galaxy"], step["albums"]) for step in found] == [(3, [2, 3, 4]), (8, [0, 1]), (9, [5])]


    def test_without_two_galaxies_or_enough_albums_with_a_year_there_is_no_career():
        years = dict.fromkeys(range(6), 1970)

        assert career(range(6), years, dict.fromkeys(range(6), 1)) == []
        assert career(range(6), years, {0: 1, 1: 1, 2: 1, 3: 1, 4: 1, 5: 2}) == []
        assert career(range(6), {0: 1970}, {i: i % 2 for i in range(6)}) == []
    ```

### Building it {#build}

One pull request, after the universe is on the first page and the tab of the scenes is there. Nothing in the load changes.

- `analytics/people.py` gives the credits of a person, and `album_place` the galaxy of each album. `career` divides them, and `tape` draws them.
- One template for both pages, as the page of an artist and that of a person show the same.
