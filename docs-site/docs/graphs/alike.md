---
icon: lucide/blend
---

# How Alike Two Albums Are

There is a line between **Low Sun** and the jazz, made of one person. There is also one between **Low Sun** and **Noon**, made of one person as well. Are they worth the same? Anyone who knows the records would say no. This page is about how the app can know that too.

For every two albums it works out two numbers between 0 and 1: how alike they are by **who is on them**, and how alike by **style**. 0 is nothing in common, 1 is the same. The numbers below are of [the small collection](index.md#example).

## 💎 Rare says more {#rare}

Two albums that share a session drummer who is on half of your records have little in common. Two that share a harp player who is on only those two have a lot. So everyone gets a weight: the fewer of your albums they are on, the heavier.

| Who | On how many of the six | Weight |
| --- | ---------------------- | ------ |
| Vera, Milo | 3 | 0.69 |
| Theo, Ida, Rex | 2 | 1.10 |
| Jon | 1 | 1.79 |

Jon is the rarest, but he is on one album only, so he ties nothing. He does count in another way: he makes his album a little less like the others, as he is something they do not have.

Styles are weighed in the same way. That two albums are both Rock says next to nothing; that both are Exotica does.

The weight depends on **your** collection. In a collection of only jazz, Hard Bop says little. In one with three jazz records, it says much.

## 📐 From weights to one number {#number}

What two albums share is set against everything that is on them. This way a long line-up does not win by being long.

**Night Ferry** and **Harbour Lights** share Theo and Milo. The only one they do not share is Vera, so they are alike for **0.88**. **Night Ferry** and **Low Sun** share only Vera, who is not so rare, and both have others: **0.25**.

<div class="graph-play" data-scene="number"></div>

!!! note "For who wants the name"

    This is the cosine similarity, with the inverse document frequency as weight. It is how search engines compare texts: an album is the text, and the players are its words.

## 👪 Styles that are family {#family}

**Night Ferry** is Hard Bop and **Slow Tide** is Modal. By the letter they share no style. Yet anyone with a jazz collection knows that these are neighbours, and Discogs does not say so.

The collection itself does. **Harbour Lights** is both. When two styles are often on the same album, or with the same artist, they are family, and the more often the closer. In the small collection that makes Hard Bop and Modal family for 0.25, and Indie Rock and Lo-Fi as well. Hard Bop and Lo-Fi never meet, so they are not.

A related style then counts for a part:

| Night Ferry and Slow Tide | Alike by style |
| ------------------------- | -------------- |
| By the letter | 0 |
| With related styles | 0.19 |

<div class="graph-play" data-scene="family"></div>

It is no knowledge from a book about music: it is what your own records say. In another collection other styles can be family.

## ➕ Why people and style apart {#two}

Each says something the other does not.

- **People** find what a label does not tell: the jazz players on a pop record.
- **Style** reaches where no one is named. Of many albums Discogs knows only the band.

They are kept apart until the end, so the app can always say **why** two albums belong together: "both with Vera", or "both Lo-Fi". A number without a reason would not help you choose a record.

## 🔎 What we know now {#so-far}

| Low Sun and | Shared | By people | By style |
| ----------- | ------ | --------- | -------- |
| Noon | Rex, Lo-Fi | 0.60 | 0.77 |
| Slow Tide | Vera | 0.38 | 0 |
| Night Ferry | Vera | 0.25 | 0 |

So Low Sun belongs with the rock, and is not quite like the rest of it. It has lines to the jazz that its neighbours do not have. To see whether that is special, you have to look at all lines at once.

## 🚪 From here {#from-here}

- **In the app**: [**Close to it**](../user/collection.md#record), on the page of a record.
- **In the code**: [Albums that are close](../developer/discogs-etl.md#alike), with the outcome of the trial.
- **Next**: [From alike to galaxies](galaxies.md)
