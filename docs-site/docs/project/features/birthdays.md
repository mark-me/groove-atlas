---
icon: lucide/cake
---

# Records with a birthday

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.17.0](../roadmap.md#v0170) | Planned | [#356](https://github.com/mark-me/groove-atlas/issues/356) | [Your year in records](year-in-records.md) · [Through the years](through-the-years.md) · [The year of the music and of the pressing](two-years.md) |

## Why

An album that turns fifty is a good reason to play it. The app knows from which year your music is, but never says that it is a special one.

## What you see

- **On Home** a card **Turns 50 this year**: one album with a birthday, another each day.
- **In Years**, in **Figures**, all albums that have a birthday this year, by age, the oldest first.

## Rules

- **A birthday** is turning 25, 50, 75 or 100. Every ten years as well would make it nothing special: in 2027 that is 141 albums of one collection, instead of 33.
- **It lasts all year.** Discogs often knows no more than the year, so the app does not name a day.
- **The year of the music counts**, not that of the pressing. A pressing from 2020 of an album from 1977 turns fifty in 2027.
- **An album without a known year of the music** has no birthday. The year of its pressing does not take its place here, as it would celebrate the wrong thing.
- **An album is there once**, whatever pressings you have.
- **The same card all day**, as with the others of today. It is never the album that another part of **Home** shows that day.
- **A year without birthdays**: the card and the list are not there.

## Not included

- **The birthday of an artist**, as a load does not have it.
- **A message** on the day itself.

## Open questions

- **A fifth card on Home, or in turns?** **Where to today?** has four cards now. The advice is to let it take turns with **When your music is from**, which is about years too and changes the least.
- **Is an evening of birthdays worth it?** [An evening](an-evening.md) could take its seven records from them. The advice is to wait and see whether the card is used.

## Done when

- [ ] The card and the list show the albums that turn 25, 50, 75 or 100 this year, checked by a test
- [ ] A later pressing goes by the year of the music, checked by a test
- [ ] A year without birthdays shows nothing, checked by a test
- [ ] It works with the keyboard and on a screen of 360 pixels wide
- [ ] The user guide describes it

## How it could be built {#how}

No new load is needed. [Your year in records](year-in-records.md) ends with the birthdays of the next year, by the same rules, so what is made there can be used here.

| Tried on 1,483 records | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 |
| ---------------------- | ---- | ---- | ---- | ---- | ---- | ---- | ---- |
| Turn 25 | 19 | 15 | 18 | 14 | 16 | 11 | 14 |
| Turn 50 | 16 | 17 | 23 | 14 | 10 | 14 | 11 |
| Turn 75 | 3 | 1 | 3 | 7 | 14 | 30 | 35 |
