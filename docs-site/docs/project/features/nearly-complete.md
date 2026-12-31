---
icon: lucide/circle-check
---

# Nearly complete

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.14.0](../roadmap.md#v0140) | Done | [#317](https://github.com/mark-me/groove-atlas/issues/317) | [User guide](../../user/discover.md#nearly) · [The best known you do not have](best-known.md) · [A new page for Discover](discover-page.md) · [Where your music comes from](places.md) · [D11](../decisions.md#d11) |

## Why

**Discover** has the best known albums you miss. It does not say of which artists you miss only a few, while that is a good reason to look for a record.

## What you see

**Discover** has a part **Nearly complete**, below the covers, with a button at the top of the page that leads to it: the artists of whom you miss one to three studio albums. What you have is small, and what you miss is large, at its place in the years. An album you miss opens its page, or Discogs when it has none, and has **Not for me**.

![Four artists below each other, each with a row of covers they have and one or two larger ones in a dashed frame that are missing](../../images/sketches/nearly-complete.webp){ loading=lazy }

The picture is a mock-up with a real collection, sorted by hand, and its covers are blurred.

## Rules

- **Nearly** is one to three albums to go, while you have at least twice as many. So one of two is not nearly.
- **What a studio album is, comes from Wikidata**: Discogs does not say it of an album with more than one version, and has no word for a live album. An album counts when Wikidata calls it a studio album, or just an album. Not when it also says live, compilation, soundtrack, remix, video, single or EP.
- **An album that Wikidata does not know** is left out, whether you have it or not. The part says that it goes by what Wikidata knows, so it never says that you have everything.
- **Only with Wikidata on** ([D11](../decisions.md#d11)). It is the switch that is there for [the places](places.md), and its text then says that it is for the albums too. Wikidata gets the numbers of artists, as it does now, and not which albums you have. With it off, the part has one sentence and a link to the switch. Until the next load it says that the load will ask.
- **Which artists**: those with three albums or more in your collection, "Various" not among them.
- **Only what is in the list of the artist at Discogs** counts, as in the rest of **Discover**.
- **Any version counts as having the album** ([D4](../decisions.md#d4)). What you chose [Not for me](not-for-me.md) for is not missing, so an album that does not belong there can be taken out.
- **The order**: the fewest to go first, and then the most that you have.
- **The first ten artists** are shown, and the line below them opens the others. The genre and the decade above **Discover** do not change this part.
- **Nobody nearly complete**: the part is left out.

## Not included

- **The same on the page of an artist**: a button there for the studio albums you miss was the other variant. It can follow with the same data.
- **Live albums, soundtracks, singles and compilations** that you miss.
- **A list of who is complete**, as Wikidata does not know every album.

## How it is built {#how}

- **The question**: by the number of the artist at Discogs (`P1953`), the works they perform (`P175`) that have a number of a master there (`P1954`), with what they are (`P31`) and which form they have (`P7937`). The studio album is `Q208569` and the album `Q482994`. Left out are `Q222910` (compilation), `Q209939` (live), `Q134556` (single), `Q169930` (EP), `Q4176708` (soundtrack), `Q963099` (remix), and `Q10590726` and `Q20089094` (video).
- **It was tried** on 2026-12-31 with a collection of 1,412 albums. The 139 artists took three questions of 50 artists, each answered within six seconds, and 131 had an album. Of seven artists that were sorted by hand, the missing albums came out the same but for a few extra, such as an early compilation that Wikidata calls an album. Remix and video albums were not left out yet.
- **Not every number is one**: Wikidata has a few with a text in them. Those are skipped.
- **In the load** it comes with the places, after everything of Discogs. When Wikidata does not answer, what was there stays and the next load asks again. An answer is asked for again after half a year.
- **The kind of every album is kept**, so also which are compilations or live albums: [the line-up of a band](line-up.md) needs that.

## Done when

- [x] **Discover** shows who is nearly complete by the rules above, checked by a test
- [x] A live album, a compilation and a single do not count, and neither does an album that Wikidata does not know, checked by a test
- [x] A load goes on when Wikidata does not answer or gives a number that is none, checked by a test
- [x] With Wikidata off nothing is asked, and the page says how to turn it on, checked by a test
- [x] It works with the keyboard and on a screen of 360 pixels wide
- [x] The user guide describes it, and the settings say what Wikidata gets
