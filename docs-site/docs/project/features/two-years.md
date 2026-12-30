---
icon: lucide/calendar-range
---

# The year of the music and of the pressing

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.12.0](../roadmap.md#v0120) | Done | [#265](https://github.com/mark-me/groove-atlas/issues/265) | [Through the years](through-the-years.md) · [Any version of an album counts](../decisions.md#d4) |

## Why

A record from 2020 can hold music from 1971. Both years matter, for other questions: the first says what you listen to, the second what you have in your hands. In a collection of 1,483 records 638 are a later pressing. The app mostly uses the year of the music, but only the page of a record names both, and in **Figures** they were mixed up ([#258](https://github.com/mark-me/groove-atlas/issues/258)).

## What you see

- **Everywhere one way to write it**: `1971`, and `1971 · 2020 pressing` where the pressing is from another year and that matters.
- **In Figures a switch**: **The music** or **Your pressings**. The record with its rays, the list and the covers follow it.
- **From the time itself, or later**: for each decade of music, how many of your records were pressed in the year it came out, how many later, and of how many Discogs does not know both years.

## Rules

- **Which year counts where**:

    | Year | Where |
    | ---- | ----- |
    | Of the music | Decades, the tuner, careers, scenes, the universe, what you miss |
    | Of the pressing | The page of a record, value, rare and wanted |

- **Both years** are on the page of a record, on the covers of a year in **Figures**, and with the prices. Elsewhere only that of the music is there, without a word about it.
- **The year of the music** is that of the first version at Discogs. When it is not known, that of the pressing counts, and the page says for how many.
- **The year of the pressing** has no such way out: a record without it is not in the picture of **Your pressings**, and the line below says how many there are.
- **From the time itself** is a pressing from the same year as the music. It need not be the first pressing: Discogs does not say so.
- **A pressing before the music** is a mistake at Discogs. It counts as from the time itself.
- **The switch is in the address**, and **The music** is how the page opens.
- **A copy counts by itself**: with two pressings of an album, each has its own year.

## Not included

Whether a pressing is the first one, the year of a recording that came out much later, and decades by pressing in the tuner.

## How it works {#how}

`SQL_YEAR` in `analytics/artists.py` has the year of the music, with that of the pressing when it is not known, and says which of the two it is. It gets the year of the pressing as a column of its own. Nothing has to be loaded again.

## Done when

- [x] The two years are never mixed up on a page, checked by a test with a reissue
- [x] The parts of a decade add up to its records, checked by a test
- [x] The switch works without scripts, with the keyboard and on a screen of 360 pixels wide
- [x] The guide says which year is meant where
