---
icon: lucide/gallery-vertical-end
---

# Everything an artist made

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.8.0](../roadmap.md#v080) | Done | [#179](https://github.com/mark-me/groove-atlas/issues/179) | [The page of an artist in parts](artist-page-in-parts.md) · [The work of an artist at a glance](work-at-a-glance.md) · [An artist as a solar system](solar-system.md) · [A collection to wander through](collection-pages.md) · [D4](../decisions.md#d4) |

## Why

The page of an artist shows the same work three times: your records, all releases as dots in a graph, and what you miss as a list in boxes. To see where the gaps are you have to put the three together yourself, and two of them are in a tab.

## What you see

The page opens as the new pages of [the collection](collection-pages.md) and of [a record](record-page.md) do: the picture large, the name, how many records you have and miss, the genres and styles, the text about the artist, and the buttons to **Connections** and to Discogs.

Below it is **Everything they made**: the covers of all their work, decade by decade. What you have is in full colour in a yellow frame. What you miss is dimmed in a dashed one. A cover is larger when more people at Discogs have it, and below it are the title, the year and that number. **All**, **You have** and **You miss** choose what is shown, each with its number.

Then follow, below each other and without tabs, the [solar system](solar-system.md), **On your records by others** and [Also appears on](also-appears-on.md), as they are now.

## Rules

- **It takes the place** of **Your records**, [The work at a glance](work-at-a-glance.md) and **Not in your collection**, and holds every release that those three do.
- **An album you have in any version** counts as one you have ([D4](../decisions.md#d4)), and is there once. Two different records of yours are both there.
- **There are three sizes**: a third of the work of this artist in each, the best known the largest. When Discogs did not say how many people have them, all are the middle size and the page says so. One without a number among others has the middle size too, and releases that as many people have are as large.
- **Within a decade** the order is that of the year, then the title. What has no year comes last, under **Without a year**.
- **A long list** starts with everything you have and the 24 best known you miss. **Show more** adds the next 24. The numbers on the buttons are always those of all the work.
- **A decade without anything to show** is left out.
- **An artist with nothing to miss** has no buttons, as there is nothing to choose.
- **What is shown is in the address**, so going back returns to it, and the buttons work without JavaScript.
- **Choosing a cover** opens your record in the app, or the release at Discogs.
- **Having or missing** is said in words too, for who does not see the frame. The dimming is never the only sign.
- **A genre or style** leads to its station on the tuner. Coming from a station, there is a way back to it.
- **Old addresses** with a tab in them lead to the part that was in that tab.
- **The date** on which Discogs gave the list stays at the foot of the page.

## Not included

The graph, whose height told more precisely how many people have a release: the number below a cover says it now. Telling albums from singles, and other content for the parts below.

## Open questions

None.

## Done when

- [x] Every release that is on the page now is on the new one, once, checked by a test
- [x] The numbers on the buttons are right, also when not everything is shown, checked by a test
- [x] An artist without years, without numbers, or with only records you have, has a page that makes sense, checked by a test
- [x] An artist with hundreds of releases opens as fast as now, measured
- [x] Having and missing can be told apart without seeing colours, and with a screen reader
- [x] It works on a screen of 360 pixels wide, and with only the keyboard
- [x] An address with a tab from before still leads to its part, checked by a test
- [x] The user guide and its screenshots show the new page
