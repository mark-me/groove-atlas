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

The page of an artist and that of a person get a part **Through the galaxies**: a track for each galaxy they played in, with a block for each album of yours they are on, at its year. A track is named after whom they played with there, such as "PJ Harvey, John Parish", with the galaxy in small letters below it. So you see at once who stayed in one corner, who went from one to the next, and who went back and forth.

Choosing a block shows a card with:

- **What they did** on that album, such as "Drums, Percussion".
- **Why it is in that galaxy**: who is on many other albums there, and which styles it shares, with how many.
- A link to the record.

The galaxy below the name of a track opens it, with their albums lit up. Below the tracks are the [scenes](scenes.md) they belong to, with their years.

## Rules

- **Who has it**: someone on five or more albums with a year, with two or more of them in each of two galaxies. Everyone else has no such part.
- **The order** of the tracks is that of the middle year of their albums, so a move runs from the top left to the bottom right.
- **The albums by one artist stay together**, in the galaxy that has most of them. A band whose albums have different styles at Discogs is one job, not two. The card of an album that is in another galaxy says that it is here with the others by that artist.
- **Someone's own albums** are where they are, as those show how their own music changed. A group that is named after them counts as their own.
- **A track is named after artists**, never after its galaxy: that has the names of two artists who need not have anything to do with this person.
- **The reason** names at most two people, each on three or more others there, and two styles. The person it is about is no reason. When nothing is left, the card says that Discogs says too little about the album.
- **Without a role** at Discogs, the card says that they made the album.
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
- [ ] The albums by one artist are on one track, except someone's own, checked by a test
- [ ] Every block says what they did, and why it is there or that it is not known
- [ ] Every block leads to a record, and every track to its galaxy
- [ ] It works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [ ] The guides and the screenshots show it

## How it works {#how}

This part goes to the developer guide when it is built.

| Tried on 1,412 albums | |
| --------------------- | --- |
| People and artists with a career | 54, of whom 25 have a record of their own in the collection |
| In three galaxies or more | 12 |
| Without keeping the albums by one artist together | 75, of whom 51 had one artist on two tracks |
| Albums on the tracks | 547, all with what they did, and 538 with a reason |
| "Moved", as a sentence | tried on those 75: 20, and 14 with the years shuffled. So it is not in the design |

The owner found out why the albums have to stay together. A drummer of Nick Cave & The Bad Seeds seemed to have a tie with Tindersticks and PJ Harvey. They are on none of those albums: three of the band were in the galaxy with that name, only because Discogs calls them Indie Rock.

[Musicians as tracks](musicians-as-tracks.md) has the picture already: `tape` in `analytics/tape.py` takes tracks with `credits` (an `id_release` and the `roles`) and gives each block its place. A galaxy takes the place of a musician. The name of a track has at most three artists: it is cut off after some thirty letters on a wide screen, and is above its track on a phone.

### The code {#code}

Tested in the trial, for `src/app_explorer/analytics/career.py`. The tests go to `tests/test_career.py`, with the functions imported in a fixture that uses `app_dir`: without it an import of the app waits for Redis.

??? example "career.py"

    ```python
    """A career: in which corners of the collection someone played, with whom, and when."""

    from collections import Counter, defaultdict
    from statistics import median

    # Someone is on so many albums with a year, with so many of them in each of two galaxies
    ALBUMS, OF_EACH = 5, 2
    # An album with more people than this says little about one of them, as LINE_UP in alike.py
    LINE_UP = 40
    # Someone who is on so many other albums of a galaxy is a reason for an album to be there
    OFTEN = 3


    def career(person: int, albums: list, years: dict, galaxy: dict, leaders: dict) -> list:
        """The galaxies someone played in, the earliest first.

        The albums by one artist stay together, in the galaxy with most of them: a band whose albums
        have different styles at Discogs is one job, not two. Only someone's own albums are where they
        are, as those show how their own music changed.

        Args:
            person (int): Who it is about.
            albums (list): The albums they are on.
            years (dict): Per album its year.
            galaxy (dict): Per album its galaxy, without the loose ones.
            leaders (dict): Per album the artists it is by, as `leader` in alike.py gives them.

        Returns:
            list: Each with the `galaxy`, its `albums` by year, the artists they are `with`, those on the
                most first, and the `middle` of the years. Empty when there is too little to show.
        """
        dated = sorted((a for a in albums if years.get(a) and a in galaxy), key=lambda a: (years[a], a))
        by = defaultdict(Counter)
        for album in dated:
            for artist in leaders.get(album, ()):
                by[artist][galaxy[album]] += 1
        found = defaultdict(list)
        for album in dated:
            others = [x for x in leaders.get(album, ()) if x != person]
            home = galaxy[album]
            if others and person not in leaders[album]:
                artist = min(others, key=lambda x: (-by[x].total(), x))
                home = min(by[artist], key=lambda g: (-by[artist][g], g))
            found[home].append(album)
        if len(dated) < ALBUMS or sum(len(on) >= OF_EACH for on in found.values()) < 2:
            return []
        steps = []
        for part, on in found.items():
            artists = Counter(x for a in on for x in leaders.get(a, ()))
            steps.append({
                "galaxy": part,
                "albums": on,
                "with": sorted(artists, key=lambda x: (-artists[x], x)),
                "middle": median(years[a] for a in on),
            })
        return sorted(steps, key=lambda s: (s["middle"], s["galaxy"]))


    def because(person: int, album: int, mates: list, people: dict, styles: dict) -> dict:
        """Why an album is in its galaxy: who and which styles it shares with the others there.

        Args:
            person (int): Whose career it is. That they are on it themselves is no reason.
            album (int): The album.
            mates (list): The albums of the galaxy.
            people (dict): Per album who is on it.
            styles (dict): Per album its styles.

        Returns:
            dict: The `people` who are on at least `OFTEN` others, and the `styles`, both with the
                number of other albums, at most two of each and the most first.
        """
        others = [a for a in mates if a != album]
        who = Counter(p for a in others for p in (people.get(album, set()) & people.get(a, set())) - {person})
        which = Counter(s for a in others for s in styles.get(album, set()) & styles.get(a, set()))
        return {
            "people": sorted(((p, n) for p, n in who.items() if n >= OFTEN), key=lambda x: (-x[1], x[0]))[:2],
            "styles": sorted(which.items(), key=lambda x: (-x[1], x[0]))[:2],
        }
    ```

??? example "test_career.py"

    ```python
    # because and career of app_explorer.analytics.career


    def test_a_career_has_the_galaxies_in_the_order_of_their_years_and_with_whom():
        years, galaxy = {0: 1970, 1: 1972, 2: 1955, 3: 1957, 4: 1959, 5: 1990}, {0: 8, 1: 8, 2: 3, 3: 3, 4: 3, 5: 9}
        leaders = {0: {20}, 1: {20}, 2: {30}, 3: {31}, 4: {31}, 5: {40}}

        found = career(1, [5, 0, 1, 2, 3, 4], years, galaxy, leaders)

        assert [(step["galaxy"], step["albums"], step["with"]) for step in found] == [(3, [2, 3, 4], [31, 30]), (8, [0, 1], [20]), (9, [5], [40])]


    def test_the_albums_by_one_artist_stay_together_but_not_those_of_your_own():
        years, galaxy, by_one = dict.fromkeys(range(6), 1970), {0: 1, 1: 1, 2: 1, 3: 1, 4: 2, 5: 2}, dict.fromkeys(range(6), {20})

        assert career(1, range(6), years, galaxy, by_one) == []
        assert [step["galaxy"] for step in career(20, range(6), years, galaxy, by_one)] == [1, 2]
        # By others too, so there is a second job
        assert len(career(1, range(6), years, galaxy, by_one | {4: {30}, 5: {30}})) == 2


    def test_without_two_galaxies_or_enough_albums_with_a_year_there_is_no_career():
        years, leaders = dict.fromkeys(range(6), 1970), {i: {20 + i} for i in range(6)}

        assert career(1, range(6), years, dict.fromkeys(range(6), 1), leaders) == []
        assert career(1, range(6), years, {0: 1, 1: 1, 2: 1, 3: 1, 4: 1, 5: 2}, leaders) == []
        assert career(1, range(6), {0: 1970}, {i: i % 2 for i in range(6)}, leaders) == []


    def test_the_reason_is_who_is_on_enough_others_and_the_styles_with_how_many():
        people, styles = {0: {1, 2}, 1: {1}, 2: {1, 2}, 3: {1}}, {0: {"Bop", "Modal"}, 1: {"Bop"}, 3: {"Punk"}}

        assert because(9, 0, [0, 1, 2, 3], people, styles) == {"people": [(1, 3)], "styles": [("Bop", 1)]}
        assert because(1, 0, [0, 1, 2, 3], people, styles)["people"] == []
    ```

### Building it {#build}

One pull request, after the universe is on the first page and the tab of the scenes is there. Nothing in the load changes.

- `analytics/people.py` gives the credits of a person, and `album_place` the galaxy of each album. `career` divides them, with `leader` of `alike.py` for who an album is by, and `tape` draws them. `because` works out the card.
- One template for both pages, as the page of an artist and that of a person show the same.
