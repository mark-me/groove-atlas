---
icon: lucide/disc-3
---

# What a label released that you do not have

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.14.0](../roadmap.md#v0140) | Done | [#318](https://github.com/mark-me/groove-atlas/issues/318) | [User guide](../../user/collection.md#label-missing) · [The page of a label](label-page.md) · [Nearly complete](nearly-complete.md) · [Details of the albums you miss](album-details.md) · [D4](../decisions.md#d4) · [D11](../decisions.md#d11) |

## Why

The page of a label is about your own albums. What else it released can lead to artists you do not have yet, which **Discover** cannot: that goes by the artists you have.

## What you see

The page of a label has a button **Show what I miss**. After the next load, the page has the albums you do not have in two rows: first those by artists you do not have yet, then those by artists you have. An album opens its page, or Discogs when it has none, and has **Not for me**.

![The page of a label with two rows of covers: albums by artists that are not in the collection, and albums by artists that are](../../images/sketches/label-missing.webp){ loading=lazy }

The picture is a mock-up, and its covers are blurred. The five without a cover are examples.

## Rules

- **Only for labels you turn on.** The button says that Wikidata then gets the number of this label at Discogs, and that the next load asks. **Stop showing** turns it off, and the next load removes what was fetched.
- **Only with Wikidata on** ([D11](../decisions.md#d11)). With it off, there is a link to the switch in the place of the button.
- **The albums come from Wikidata, and not from the list of the label at Discogs.** That list is by pressing, so one album is on it many times. Wikidata has each album once, with its number at Discogs.
- **What counts as an album** is as in [Nearly complete](nearly-complete.md#rules), so without live albums, soundtracks and compilations.
- **Any version counts as having the album**, on whichever label yours is ([D4](../decisions.md#d4)). What you chose [Not for me](not-for-me.md) for is left out.
- **An artist you have** is one with a record of their own in your collection. Someone who only plays on one counts as new.
- **The best known first**: those with an article in the most languages of Wikipedia, and then by the year. How many people at Discogs have them is only known after asking for each.
- **At most 200 albums** of a label are kept, half of them by new artists when there are that many. Each row shows twelve, and the line below it opens the others.
- **Covers come from Discogs**, with [the details](album-details.md): for the first 50 albums of a label. They come before those of your own artists, and take at most half of what one load fetches: after them, a large collection would wait months for these covers. Until then an album has the standard picture.
- **A label that Wikidata does not have**, or has no albums of, says so. Labels for reissues are often among them.
- **What you turned on is kept** in `labels.yml` in the data folder, as [Not for me](not-for-me.md) is in `hidden.yml`. A load and an update leave it alone.

## Not included

- **The label as a choice in Discover**, which was the other variant: most of that is there already.
- **All your labels by themselves**: the owner of the tried collection has 555, and 81 of them with five albums or more.
- **Labels of which you have no record**, and which labels belong to the same company.

## How it is built {#how}

- **The question**: by the number of the label at Discogs (`P1955`), the works on it (`P264`) with the number of a master (`P1954`), what they are, by whom (`P175`, with `P1953`), from when (`P577`), and how many articles there are (`wikibase:sitelinks`).
- **It was tried** on 2026-12-31 with four labels, one question for each, answered in one to five seconds:

| Label | Albums | In the collection | Missing | By artists that are not in it |
| ----- | ------ | ----------------- | ------- | ----------------------------- |
| Blue Note | 680 | 36 | 644 | 439 |
| 4AD | 214 | 14 | 200 | 163 |
| Domino | 245 | 9 | 236 | 212 |
| Anti- | 124 | 8 | 116 | 107 |

- **What it does not have**: Music On Vinyl, DOL and four other labels of the largest 36 have no album there.
- **In the load it comes first**, before Discogs, so the covers come in the same load. When Wikidata does not answer, the load goes on.
- **It comes after [Nearly complete](nearly-complete.md)**, and shares its rules for an album and its part of the load.

## Done when

- [x] A label can be turned on and off on its page, and an update or a load keeps that, checked by a test
- [x] The two rows follow the rules above, with an album in any version not among them, checked by a test
- [x] Nothing is asked for a label that is not turned on, or with Wikidata off, checked by a test
- [x] A load goes on when Wikidata does not answer, checked by a test
- [x] A label without anything at Wikidata says so
- [x] It works with the keyboard and on a screen of 360 pixels wide
- [x] The user guide describes it
