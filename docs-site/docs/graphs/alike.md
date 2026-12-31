---
icon: lucide/blend
---

# How Alike Two Albums Are

There is a line between **The Low End Theory** and **Miles Smiles**, made of one person. There is also one between **The Low End Theory** and **Ill Communication**, made of one person as well: Q-Tip. Are they worth the same? Anyone who knows the records would say no. This page is about how the app can know that too.

For every two albums it works out two numbers between 0 and 1: how alike they are by **who is on them**, and how alike by **style**. 0 is nothing in common, 1 is the same. The numbers below are of [the small collection](index.md#example).

## 💎 Rare says more {#rare}

Two albums that share a session drummer who is on half of your records have little in common. Two that share a harp player who is on only those two have a lot. So everyone gets a weight: the fewer of your albums they are on, the heavier.

| Who | On how many of the six | Weight |
| --- | ---------------------- | ------ |
| Ron Carter | 4 | 0.41 |
| Herbie Hancock, Q-Tip | 3 | 0.69 |
| Hubbard, Williams, Shorter, Phife Dawg, Ali Shaheed Muhammad | 2 | 1.10 |
| Miles Davis, Beastie Boys | 1 | 1.79 |

Miles Davis has the highest weight here, and still ties nothing: he is on one of these six only. He does count in another way: he makes his album a little less like the others, as he is something they do not have. And Ron Carter, on whom the whole story hangs, has the lowest. In a small collection with him on most of the jazz he says little.

Styles are weighed in the same way. That two albums are both Rock says next to nothing; that both are Exotica does.

The weight depends on **your** collection. In a collection of only jazz, Hard Bop says little. In one with three jazz records among a thousand others, it says much.

## 📐 From weights to one number {#number}

What two albums share is set against everything that is on them. This way a long line-up does not win by being long.

**Maiden Voyage** and **Speak No Evil** share Hancock, Hubbard and Carter, and each has one other player. That makes them alike for **0.61**. **Maiden Voyage** and **The Low End Theory** share only Carter, who is on most of the six, and all others are different: **0.05**.

<div class="graph-play" data-scene="number"></div>

!!! note "For who wants the name"

    This is the cosine similarity, with the inverse document frequency as weight. It is how search engines compare texts: an album is the text, and the players are its words.

## 👪 Styles that are family {#family}

**Maiden Voyage** is Hard Bop and Modal, **Speak No Evil** is Hard Bop and Post Bop. By the letter they share one style of three. Yet anyone with a jazz collection knows that Modal and Post Bop are neighbours, and Discogs does not say so.

The collection itself does. **Miles Smiles** is both. When two styles are often on the same album, or with the same artist, they are family, and the more often the closer. In the small collection that makes Modal and Post Bop family for 0.25. Boom Bap and Jazzy Hip-Hop, which are together twice, are closer: 0.50. Modal and Boom Bap never meet, so they are not family.

A related style then counts for a part:

| Maiden Voyage and Speak No Evil | Alike by style |
| ------------------------------- | -------------- |
| By the letter | 0.28 |
| With related styles | 0.55 |

<div class="graph-play" data-scene="family"></div>

It is no knowledge from a book about music: it is what your own records say. In another collection other styles can be family.

## ➕ Why people and style apart {#two}

Each says something the other does not.

- **People** find what a label does not tell: the jazz player on a hip-hop record.
- **Style** reaches where no one is named. Of many albums Discogs knows only the band.

They are kept apart until the end, so the app can always say **why** two albums belong together: "both with Ron Carter", or "both Boom Bap". A number without a reason would not help you choose a record.

## 🔎 What we know now {#so-far}

| The Low End Theory and | Shared | By people | By style |
| ---------------------- | ------ | --------- | -------- |
| Midnight Marauders | Q-Tip, Phife Dawg, Ali Shaheed Muhammad, and all three styles | 0.97 | 1.00 |
| Ill Communication | Q-Tip, Conscious | 0.14 | 0.20 |
| Maiden Voyage, Speak No Evil | Ron Carter | 0.05 | 0 |
| Miles Smiles | Ron Carter | 0.04 | 0 |

So The Low End Theory belongs with the hip-hop, without any doubt. But it has three lines to the jazz, however thin, and Midnight Marauders, which is nearly the same in everything else, has none. To see whether that is special, you have to look at all lines at once.

## 🚪 From here {#from-here}

- **In the app**: [**Close to it**](../user/collection.md#record), on the page of a record. [**An evening**](../user/discover.md#evening) goes along these lines, from one artist to another.
- **In the code**: [Albums that are close](../developer/discogs-etl.md#alike), with the outcome of the trial.
- **Next**: [From alike to galaxies](galaxies.md)
