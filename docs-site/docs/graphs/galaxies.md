---
icon: lucide/orbit
---

# From Alike to Galaxies

So far the story was about two records at a time. Now take a step back and look at all lines together.

Nobody tells the app that there is a jazz corner. It finds groups by looking at the lines only. This page says how, and why the outcome is a choice as well as a finding.

## ✂️ Only the strongest lines {#strongest}

In a large collection nearly every album is a little like hundreds of others. All those faint lines together drown the few that matter. So an album keeps the fifteen it is the most like by people, and the fifteen by style. The two are then added up, and an album that is alike in both ways gets the heaviest line.

This is the small collection, with the heavier lines drawn thicker:

```mermaid
flowchart LR
    subgraph one [" "]
        MV[Maiden Voyage] === MS[Miles Smiles]
        MS === SN[Speak No Evil]
        MV === SN
    end
    subgraph two [" "]
        L[The Low End Theory] === MM[Midnight Marauders]
        L --- IC[Ill Communication]
        MM --- IC
    end
    MV -.- L
    MS -.- L
    SN -.- L
```

## 🧲 More ties inside than out {#groups}

A **group** is a set of points with more ties to each other than you would expect if the same lines had been drawn at random. The computer looks for the division that has the most of that. It starts with every album alone, and keeps moving albums, and then whole groups, to where they add the most, until nothing gets better.

Here that gives the two groups of the drawing. Nobody said "jazz" or "hip-hop". The names of the styles were not even looked at, only whether they were the same or family.

This is how it goes for a made-up collection that is a little larger. The groups are what the method of the app finds in it.

<div class="graph-play" data-scene="groups"></div>

!!! note "For who wants the name"

    The measure is the modularity, and the way to find a good one is the Leiden method, from [igraph](https://python.igraph.org).

## 🔭 How many there are is a choice {#how-many}

The last two steps of the picture above show it. Is jazz one corner, or are bop and swing two? Both are true, as with a map: a country and its provinces. The method has a setting for this, the **resolution**: how fine it looks. The app tries several, and takes the one that gives about ten galaxies, as that is what a person can still take in. Inside a large galaxy it looks once more, finer, for the groups in it.

So "your collection has ten corners" is not a fact about your collection. *Which* albums share a corner is what the records say.

## 🧹 Tidying up {#tidy}

- **A group that is too small** joins the one it has the strongest ties with, as a whole. Moving its albums one by one tore bands apart.
- **An outsider** is in a galaxy but has something in common with hardly anyone there. Nearly always Discogs has no style for it.
- **A loose album** has no ties that count at all. It floats between the galaxies, as putting it somewhere would be a lie.

## 🏷️ A name for a galaxy {#names}

A galaxy is called after the two artists with the most albums in it, such as "Around Miles Davis & Chet Baker". That is a signpost, not a description: most albums in it are by others, who may never have met those two. [What can go wrong with that](trust.md#names) showed in the trial.

The styles below the name are those that are more common there than in the rest of the collection. Otherwise half of the galaxies would be called Rock.

## ⚓ Why a load moves nothing {#still}

The best division hangs on small things. Add one album, and another division can be just a little better, with a hundred albums in another place. Both are as good, but you would lose your way in your own collection every week.

<div class="graph-play" data-scene="still"></div>

So a new album takes a place in what is there, with those it is the most like. Only when more than one in twenty albums is new, everything is divided again.

## 🌉 What ties two galaxies {#bridges}

This is where the record from the shelf comes back. Between two galaxies there are few lines, and sometimes nearly all go through one album. In the small collection that is **The Low End Theory**: Ron Carter plays bass on it, and he is on all three jazz records. Take that one album away, and by who is on them the two halves have nothing to do with each other.

<div class="graph-play" data-scene="bridge"></div>

Such a **bridge** is often the most interesting record of the two corners: the one with which you can get someone from one side to the other.

## ⭕ An album you miss {#missed}

To find where an album you do not have would belong, the same is asked as for a new one: which of yours is it the most like? Say you miss **Doo-Bop**, the last studio album of Miles Davis, made with the hip-hop producer Easy Mo Bee. Where would you put it? Its styles at Discogs, such as Fusion and Contemporary Jazz, are on none of the six, so they say nothing here. Miles Davis is on **Miles Smiles**, and that decides: it goes to the jazz corner. By ear you might have put it on the other side, and that is no less true. The app only knows [what it was given](trust.md#discogs).

## 🔎 What we know now {#so-far}

This is the insight: **The Low End Theory is the only way from your hip-hop to your jazz, by who is on them.** It is not a fact that was looked up. It is what is left when you read the sleeves, choose what counts, draw the lines, weigh them, and see where they are few.

The record is found. But a record does not walk from one corner to the other. Someone did.

## 🚪 From here {#from-here}

- **In the app**: [The universe](../user/home.md#universe) on the first page shows the galaxies and what ties them, and each opens in its groups.
- **In the code**: [The galaxies](../developer/discogs-etl.md#galaxies) has how the albums are divided, and [the design](../project/features/universe.md#tried) what was tried.
- **Next**: [People and time](people.md)
