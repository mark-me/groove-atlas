---
icon: lucide/link
---

# Who and What Counts

Turn over the sleeve of **The Low End Theory** and you find more names than you would think: who raps, who plays, who recorded and mixed it, who took the photograph. Discogs has nearly all of them.

It is tempting to use everything. But a graph is as good as its lines. Tie everything to everything, and every picture becomes one grey ball in which no record stands out. So the story starts with leaving things out.

## 🎷 Playing makes a tie {#playing}

Discogs names everyone who worked on a record, from the singer to who cut the lacquer. The app counts those who shape the music: playing, singing, arranging, conducting and producing. It leaves out writing, recording, mastering and design ([D5](../project/decisions.md#d5)).

- **A songwriter** is not on a record for having written it. Otherwise everyone who ever recorded a standard would be tied to everyone else who did.
- **A mastering engineer** can be on hundreds of records that have nothing in common but the studio.

<div class="graph-play" data-scene="counts"></div>

For [scenes](people.md#scenes) and [families](people.md#families) it is stricter still: a producer alone does not count, as one producer can tie a whole label together. For the same reason, someone without a record of their own on your shelf does not come into [the network](build.md#given) by producing alone.

## 👤 Who is nobody {#nobody}

"Various", "No Artist" and "Unknown Artist" look like artists at Discogs, with a number like everyone else. As a point they would tie all compilations to each other. So they are nobody: not in the network, and not in the list of people.

An album with a very long line-up is a milder form of the same problem. A box with a hundred players ties each of them to ninety-nine others, though most never met. Where people are compared by who they were on an album with, albums above forty people do not count.

## 💿 An album, not a pressing {#albums}

You can have the same album twice: the first pressing and a reissue. For what belongs together they are one, so all versions are one point ([D4](../project/decisions.md#d4)). Otherwise the closest thing to any album would be itself.

## 🔀 Artists or albums as points {#points}

This choice matters more than any other.

**Artists as points** answers who played with whom. But an artist is not in one place: Ron Carter played with Miles Davis in the sixties, and with A Tribe Called Quest in 1991. As one point he is in both corners at once, and pulls them together.

**Albums as points** solves that. An album has one line-up, one year, and a few styles. An artist is then not a point but a thread, running past all their albums. They can be in several corners, and that is no longer a problem but [something to show](people.md#careers).

<div class="graph-play" data-scene="points"></div>

**Both** are points when you look for a way. A step goes from an artist to an album they are on, and from there to someone else on it:

```mermaid
flowchart LR
    M(("Miles Davis")) --- MS[Miles Smiles] --- R(("Ron Carter")) --- L[The Low End Theory] --- Q(("Q-Tip"))
```

No record here has both Miles Davis and Q-Tip on it. They are two albums apart, and the picture says which.

## 🏷️ Why a style is not a point {#styles}

It is tempting to give styles a point too, with a line to each album that has them. It was tried, and does not work: a style such as Alternative Rock is on hundreds of albums, so every album is two steps from every other. Styles are of use in another way: as [a reason why two albums are alike](alike.md).

## 🔎 What we know now {#so-far}

Of the names on The Low End Theory those are left who are to be heard on it: the three of the group, and a bass player, Ron Carter. We also know what we want to compare: albums, as those have one line-up and one place in time.

What we have is a list of names per record. Next, it has to become a graph.

## 🚪 From here {#from-here}

- **In the app**: [Connections](../user/connections.md#connections) has the kinds of tie, to switch on and off, and [People](../user/connections.md#people) says who counts.
- **In the code**: [The network of artists](../developer/discogs-etl.md#network) in the developer guide, and `roles.py`, which reads the credits. Albums as steps are in [the way from one artist to another](../developer/web-app.md#way).
- **Next**: [Building a graph](build.md)
