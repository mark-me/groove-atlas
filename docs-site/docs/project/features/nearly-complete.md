---
icon: lucide/circle-check
---

# Nearly complete

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.14.0](../roadmap.md#v0140) | Planned | [#317](https://github.com/mark-me/groove-atlas/issues/317) | [The best known you do not have](best-known.md) · [A new page for Discover](discover-page.md) · [Everything an artist made](artist-work.md) |

!!! note "Still a choice"

    Nothing here is decided. The pictures are mock-ups with a real collection, and the covers in them are blurred. The choice goes in [the issue](https://github.com/mark-me/groove-atlas/issues/317). After it, only what was chosen stays on this page, with its rules and its checks.

## Why

**Discover** has the best known albums you miss. It does not say of which artists you miss only one or two, while that is a good reason to look for a record.

## What you see

### Variant A: in Discover {#a}

A part of **Discover** with the artists of whom one or two studio albums are missing. What you have is small, and what you miss is large, at its place in the years.

![Four artists below each other, each with a row of covers they have and one or two larger ones in a dashed frame that are missing](../../images/sketches/nearly-complete-a.webp){ loading=lazy }

### Variant B: on the page of an artist {#b}

The page of an artist says how many studio albums are missing, and a button shows only those.

![The page of an artist that says one studio album is missing, with its cover and the buttons to choose what is shown](../../images/sketches/nearly-complete-b.webp){ loading=lazy }

## Overlap

Both use what **Discover** and **You miss** have. New in A is the comparison between artists. B only makes a list that is there shorter.

**Advice: A.** Of whom you are nearly there can only be seen with the artists next to each other. B can follow later, with the same data.

## Rules

- **Only studio albums count.** Leaving out singles is not enough: of one artist 39 titles are missing, and one of them is a studio album. The others are mostly singles, live albums and compilations.
- **Only artists with three albums or more** in the collection: 139 in the one of the mock-ups.
- **Any version counts as having the album** ([D4](../decisions.md#d4)), and what you [hid](not-for-me.md) is not missing.

## Not included

A list of the singles or the live albums that are missing.

## Open questions

- **Which variant**: A, B, both, later, or not at all?
- **How does the app know a studio album?** The list of Discogs has no format for an album with more than one version. The albums in the mock-ups were sorted by hand. A trial has to show what can be asked, and how many requests that takes.

## Done when

- [ ] The choice is made
- [ ] The trial has shown how to tell a studio album, and what it costs
- [ ] This page has the rules and the checks of what was chosen
