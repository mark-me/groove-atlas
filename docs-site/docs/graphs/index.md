---
icon: lucide/share-2
---

# The Lines Between Your Records

Your shelf knows where a record stands. It does not know what it belongs with. These pages show how the app finds out, and when not to believe it.

You pull a record from the shelf: **The Low End Theory** by A Tribe Called Quest. It sits with your hip-hop, and nobody would look for it anywhere else. Yet the app draws a line from it to Miles Davis at the other end of the shelf, and says: with this one you can get from here to there.

Nobody told it so. The sleeve names who is on it, but not where else you have them. So where does the line come from?

The story follows that one record, from the names on its sleeve to the moment you know something you did not know before. You need no code or formulas to come along. The pictures play: **Play** goes through the steps, and **Next** and **Back** do so at your own pace.

## 🎼 Six records on the table {#example}

A story about a thousand records is hard to follow, so there are six. You may well know some of them, and can hear whether it is true what the pages say. The numbers are what the method of the app makes of these six.

| Album | Who is on it | Styles |
| ----- | ------------ | ------ |
| **Maiden Voyage**, Herbie Hancock, 1965 | Herbie Hancock, Freddie Hubbard, Ron Carter, Tony Williams | Hard Bop, Modal |
| **Speak No Evil**, Wayne Shorter, 1966 | Wayne Shorter, Freddie Hubbard, Herbie Hancock, Ron Carter | Hard Bop, Post Bop |
| **Miles Smiles**, Miles Davis Quintet, 1967 | Miles Davis, Wayne Shorter, Herbie Hancock, Ron Carter, Tony Williams | Hard Bop, Post Bop, Modal |
| **The Low End Theory**, A Tribe Called Quest, 1991 | Q-Tip, Phife Dawg, Ali Shaheed Muhammad, Ron Carter | Conscious, Jazzy Hip-Hop, Boom Bap |
| **Midnight Marauders**, A Tribe Called Quest, 1993 | Q-Tip, Phife Dawg, Ali Shaheed Muhammad | Conscious, Jazzy Hip-Hop, Boom Bap |
| **Ill Communication**, Beastie Boys, 1994 | Beastie Boys, Q-Tip | Conscious, Cut-up/DJ, Hardcore, Jazz-Funk |

!!! note "Not everyone is in the table"

    These are the main players. Guests, producers and some who are on one of the six only, such as George Coleman and Elvin Jones, are left out to keep the pictures readable, and the Beastie Boys are one name. The app itself takes everyone who counts. The styles are those that Discogs gave in December 2026; they differ per pressing.

Read the lists slowly and you may see it: three jazz records, three hip-hop records, and one name that is on both sides. With six records you can do that yourself. With a thousand nobody can, and that is what the rest is for.

## 🕸️ The one idea you need {#graph}

A graph is a set of **points** with **lines** between them. A line says that two points have something to do with each other, and it can have a **weight**: how much.

That is all. The rest is choosing: what is a point, what earns a line, and how heavy is it? Those choices decide what you will find, far more than the calculation that follows. So the story is mostly about them.

## 🪜 How the story goes {#story}

```mermaid
flowchart LR
    A["The sleeves<br>who, what, when"] --> B["What counts"]
    B --> C["A graph<br>points and lines"]
    C --> D["Corners<br>that nobody named"]
    D --> E["What stands out"]
    E --> F["An insight"]
```

1. [**Who and what counts**](ties.md): the sleeves are full of names. Which of them say something about the music?
2. [**Building a graph**](build.md): the names become points and lines. The same six records make three graphs, and each knows something else.
3. [**How alike two albums are**](alike.md): not every line is worth the same. What makes one heavy?
4. [**From alike to galaxies**](galaxies.md): corners come out by themselves, and The Low End Theory turns out to be in between.
5. [**People and time**](people.md): who took the music from one side to the other, and when?
6. [**Places on a map**](maps.md): now it has to be drawn. What does a place in the picture mean?
7. [**What a graph can and cannot say**](trust.md): before you believe it, how would you know if it were wrong?

Each page can be read by itself too, and ends with the way to the [user guide](../user/connections.md), which says what you can do with it, and to the [developer guide](../developer/discogs-etl.md#deriving), which says how it is made.

## 🗺️ Which question, which graph {#which}

There is not one graph in the app but several, as each question needs other points.

| Question | Points | A line means | Where |
| -------- | ------ | ------------ | ----- |
| Who has played with whom? | Artists | A member, another name, or a record together | [Connections](../user/connections.md#connections) |
| How do I get from one artist to another? | Artists and albums | Being on that album, or belonging together | [**Find the way to…**](../user/connections.md#connections) |
| What belongs with this album? | Albums | Being alike, by people and style | [**Close to it**](../user/collection.md#record), on the page of a record |
| What corners does my collection have? | Albums | The same, only the strongest | [**The universe**](../user/home.md#universe), on the first page |
| Who kept finding each other? | People | Several albums together within a few years | [**Scenes**](../user/connections.md#scenes) |
| Which bands belong together, as members went from one to another? | Artists | Someone who was in both, and plays on an album of each | [**Families**](../user/connections.md#families) |
| Which styles are family? | Styles | Often together on an album, or with one artist | [**Styles**](../user/connections.md#styles) |
| Where would an album I miss belong? | Albums | As for the universe | [**What you miss**](../user/home.md#open-stars), in an open galaxy |

**Similar artists**, on the page of an artist, is no graph: it compares the lists of genres and styles of two artists.

The story begins with [reading the sleeves](ties.md).
