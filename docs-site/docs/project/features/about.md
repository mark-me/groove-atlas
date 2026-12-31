---
icon: lucide/info
---

# About, and a smaller foot

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.16.0](../roadmap.md#v0160) | Done | [#359](https://github.com/mark-me/groove-atlas/issues/359) | [The menu and the foot](menu.md) · [Where your music comes from](places.md) · [D3](../decisions.md#d3) · [D11](../decisions.md#d11) |

## Why

Since [#279](https://github.com/mark-me/groove-atlas/issues/279) the foot of every page has the two texts that Discogs asks for, in full. That is a lot of small print below each page. And it is not quite what is asked: the link leads to the front page of Discogs, not to the data. What else the app is made of, and what it sends where, is not in the app at all.

## What Discogs asks {#terms}

From the [terms of its API](https://support.discogs.com/hc/en-us/articles/360009334593), as the owner read them on 2026-12-31:

| Text | Where |
| ---- | ----- |
| "This application uses Discogs' API but is not affiliated with, sponsored or endorsed by Discogs. 'Discogs' is a trademark of Zink Media, LLC." | Prominently on the application. It may be in the usage documentation |
| "Data provided by Discogs." | Directly next to the data, with a link to the page at Discogs that has it, and without `nofollow` |

## What you see

- **The foot** is one line: the year, Groove Atlas with its version, and **About**.
- **Data provided by Discogs.** is with the data, in small print, and its link leads to that data.
- **About** is a page with these parts:

| Part | Holds |
| ---- | ----- |
| **Groove Atlas** | The logo, what the app does in one sentence, and the version, with a link to what is new in it |
| **Your collection** | When the last load was, and how many records it found |
| **Where it comes from** | Discogs: the records, artists, covers and prices, with the first text above in full. Wikidata: the places and the studio albums, and whether it is on. Natural Earth: the borders on the map |
| **What leaves your computer** | What a load asks of Discogs and Wikidata, and that your browser gets the covers, and some files that every page needs, from the internet. Also the messages through ntfy, when they are on, and the videos of YouTube |
| **Made with** | The license, the source code, the typeface and the main packages |
| **Something wrong?** | The guide, and where to report a problem |

## Rules

- **Where the link leads**:

| Page | The link leads to |
| ---- | ----------------- |
| A record, an artist, a person, a label, an album you miss | Its own page at Discogs. The line is near the top and takes the place of the button **At Discogs**, as two of the same link is one too many |
| Artists, Records, Figures, Connections, An evening and the first page | Your collection at Discogs. The line is below what the page shows |
| What you miss, on Discover | The front page of Discogs, as there is no page with all that you miss. Each album in it has a link of its own |

- **The words are those of Discogs**, to the letter. A test compares them.
- **A page without data** has no line: logging in, the settings, About itself, and a page that does not exist.
- **The first text** is on About, and stays in the user guide and the README. It is in plain sight there, not folded away.
- **About is behind the password**, as every page ([D3](../decisions.md#d3)). The page to log in shows no data and needs neither text.
- **About is not in the menu.** The foot leads to it, on every page but the one to log in.
- **About asks nothing of anyone**: it does not look for a new version, and it works during a load.
- **Without a load yet**, **Your collection** says so, with a link to the settings.
- **Something that is off** is there too, such as Wikidata, and says that it is off ([D11](../decisions.md#d11)).

## Not included

- **A list of every package.** `uv.lock` in the source code has them all.
- **A privacy statement**, as the app has one user, and it is their own.
- **How old the data may be.** The app shows what the last load found, and About says when that was. That is honest, but not what the terms ask: six hours at most. It is a [known issue](../known-issues.md#discogs) of its own ([#361](https://github.com/mark-me/groove-atlas/issues/361)).

## Done when

- [x] The foot is one line on every page, with a link to About, checked by a test
- [x] Every page with data has the line, with the link of the table above and without `nofollow`, checked by a test
- [x] About has the first text to the letter, and so do the guide and the README, checked by a test
- [x] About says when the last load was, also when there was none, checked by a test
- [x] The password closes About, checked by a test
- [x] It works with the keyboard and on a screen of 360 pixels wide
- [x] The user guide describes it

## How it could be built {#how}

- **No new load is needed.** The name for the link to your collection is with the access to Discogs, in `secrets.yml`. When it is not there, the link leads to the front page.
- **`tests/test_discogs_notice.py`** now wants both texts at the foot of every page. It changes with this: it is the check on what Discogs asks, so it has to stay as strict.
