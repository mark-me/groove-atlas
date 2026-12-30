---
icon: lucide/telescope
---

# A new page for Discover

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.9.0](../roadmap.md#v090) | Done | [#181](https://github.com/mark-me/groove-atlas/issues/181) | [The best known you do not have](best-known.md) · [Discover as a radar](discover-radar.md) · [Details of the albums you miss](album-details.md) · [A page for an album you miss](album-you-miss.md) · [Not for me](not-for-me.md) · [Your wantlist in Discover](wantlist.md) · [A collection to wander through](collection-pages.md) |

## Why

The radar gives an overview, but around it **Discover** is a form with a button and a list of boxes. It says how many people have an album, and not why it would suit you. Going through a few dozen albums to see what you like means opening Discogs for each.

With the wantlist, the details of albums and **Not for me**, the page gets more to show and more to choose. They get their place in one go.

## What you see

- **Worth finding today**: one album you miss, shown large in the opener of [the new pages of the collection](collection-pages.md). Next to it is why it would suit you: how many records you have by the artist, who on it you know from your other records, whether it is on your wantlist, or how well known it is. Its buttons are **Open it**, **Another one** and **Not for me**.
- **The radar**, with buttons for the genre and the decade above it instead of a form. Choosing a circle shows its cover next to the radar, with the artist, the year, how many people have it and how many records you have by them. From there you open it or hide it.
- **Look through them**: a button that turns what the radar shows into a stack of covers, which you go through one at a time with **Next**, **Not for me** or **Open it**. With each cover are the people on it that you know. A button leads back to the radar.
- **The covers** of everything you miss, without boxes, the best known first. **Show more** adds the next ones.

## Rules

- **The same releases** in all parts, with the rules of [the best known you do not have](best-known.md): at most three per artist unless you ask for more.
- **One choice for the whole page**: the genre, the decade, the wantlist and more than three per artist hold for the radar, the stack and the covers. They are in the address, so going back returns to them. **Worth finding today** does not follow them.
- **A genre or decade without anything** has no button. When the two together have nothing, the page says so.
- **Of today** means the same album all day, and another one the next. It comes from the best known two hundred, first from those with the most reasons: at least thirty take turns, so it is not the same few each week. After **Another one** it is a random one of them.
- **At most three reasons** are shown, in this order: on your wantlist, someone on it that you know, records you have by the artist, how many people have it. One without an answer is left out.
- **Who is on it** is only known for albums with [details](album-details.md). For the others the page says nothing about it, and never that you know nobody.
- **The radar** keeps its [rules](discover-radar.md). On a phone it shows the best known fifty, so a circle can be chosen with a finger, and says of how many. The one nearest to the finger counts.
- **The first circle** is chosen when the page opens, so the place next to the radar is never empty.
- **The stack** has the best known two hundred of the covers, in the same order, so also what has no year and is not on the radar. It says how many there are still to go. After the last one it says that you have seen them all, or that the covers have the rest.
- **Next hides nothing.** The next time the stack starts at the beginning again.
- **Not for me** follows [its own rules](not-for-me.md), with **Undo**, and the next album takes its place at once.
- **Open it** leads to [the page of the album](album-you-miss.md), or to Discogs when it has no details.
- **The stack** works with the keyboard and with buttons. Swiping is not needed for anything. Nothing moves for who asked their device for less motion.
- **Without JavaScript** the choices, the covers and the links of the radar work, and the stack is not offered.

## Not included

Rows of albums by reason. Of those, "one away from complete" first needs a way to tell singles from albums, as [the ideas](../ideas.md) say. Learning from what you hide, and remembering what you saw in the stack.

## Open questions

None. It comes after the other features of v0.9.0, as it shows what they bring.

## Done when

- [x] The radar, the stack and the covers hold the same releases for every choice, checked by a test
- [x] A reason is only shown when it is true, also for an album without details, checked by a test
- [x] Hiding an album takes it out of every part, and Undo brings it back to its place, checked by a test
- [x] Going back from an album returns to the same choices
- [x] The stack can be used with only the keyboard, and with a screen reader
- [x] It works on a screen of 360 pixels wide, and every circle there can be chosen with a finger
- [x] With a thousand artists the page opens as fast as it does now, measured
- [x] The user guide and its screenshots show the new page
