---
icon: lucide/search
---

# Search from every page

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.20.0](../roadmap.md#v0200) | Planned | [#397](https://github.com/mark-me/groove-atlas/issues/397) | [A new first page](home-page.md) · [In the shop](in-the-shop.md) · [Who plays what](instruments.md) · [Where a record was recorded](studios.md) · [The menu gets a part for playing](play.md) |

## Why

There is one search, on **Home**, for artists, records, people and labels. The app has more to find by now: songs, and soon instruments, studios and pressing plants. Who is on another page first has to go back to **Home**, or has to know in which tab something is.

## What you see

**Search** is in the bar of every page. It finds everything the app has a page for: artists, records, people, songs, labels, instruments, studios and pressing plants, each kind under its own heading. Choose one and you are there.

![A search over the page with "night" in it, and below it the records, songs and labels with that word, each kind under its own heading with how many there are](../../images/sketches/search-everywhere.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its covers are blurred.

## Rules

- **It searches your collection**, and nothing else. When nothing is found, it offers to look for the same text under [In the shop](in-the-shop.md), which knows the albums you miss too.
- **Every word has to be there**, in any order, at the start of a word: "gelder hack" finds the studio of Van Gelder in Hackensack.
- **Capitals, accents and signs do not matter.**
- **A name that is exactly the text comes first**, then what starts with it, then the rest. Among equals, what is on the most of your albums is first.
- **The kinds have a fixed order**: artists, records, people, songs, labels, instruments, studios, pressing plants. Only a kind with an exact match goes before the others.
- **Four of each kind** are shown, with how many there are. The heading leads to all of them.
- **An artist who is also a person on records by others** is there once under each, as those are two pages.
- **What has no page yet is not found.** Without the load that brings the studios and the plants, those two kinds are not there.
- **With the keyboard**: ++slash++ opens it, the arrows go through the list, ++enter++ opens the first or the chosen one, and ++escape++ closes it. The key does nothing while you type in a field.
- **Without JavaScript** the button leads to **Home** with its search, which finds the same. The address `/?q=` keeps working.
- **On Home** the field stays where it is, as it filters the universe too.

## Not included

- **Searching at Discogs.**
- **Remembering what you searched for.**
- **Text in notes and credits**, such as "recorded in one night".

## Open questions

- **Where is the search?** A field in the bar with the answers below it, or a button that opens a search over the page. The advice is the button: it has room for all eight kinds, it is the same on a phone, and the bar is full already.

## Done when

- [ ] Each of the eight kinds is found and leads to its own page, checked by a test
- [ ] Words in any order, capitals, accents and signs give the same answer, checked by a test
- [ ] An exact name comes first, checked by a test
- [ ] With a database from before v0.19.0 it works without studios and plants, checked by a test
- [ ] The place you came from has the focus again after closing, and a screen reader says how many were found
- [ ] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [ ] The user guide describes it

## How it could be built {#how}

`analytics/search.py` does four of the eight, and reads them from the database each time. One list of all names, made once for each load and kept in memory, serves all kinds.

| Tried on 1,412 albums | Names |
| --------------------- | --- |
| Songs | 2,052 |
| Records | 1,412 |
| People | 1,313 |
| Artists | 735 |
| Studios | 702 |
| Labels | 549 |
| Pressing plants | 117 |
| Instruments | 108 |

Together 6,988 names. In the mock-up they were all searched in the browser while typing. The app does it on the server, as it does now, so a page does not get larger.
