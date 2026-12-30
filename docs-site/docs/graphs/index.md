---
icon: lucide/share-2
---

# The Graphs Explained

How the app gets from the credits on a sleeve to a picture of what belongs together.

These pages are the bridge between the two guides. The [user guide](../user/connections.md) says what you see and what you can do with it; the [developer guide](../developer/discogs-etl.md#deriving) says how it is built. Here is the idea in between: why it is made this way, and what that means for what you see. You need no code or formulas to follow it, and each page ends with the way to both sides. The pictures on them play: **Play** goes through the steps, and **Next** and **Back** do so at your own pace.

## 🕸️ What a graph is

A graph is a set of **points** with **lines** between them. The points can be anything, and a line says that two of them have something to do with each other. A line can have a **weight**: how much they have to do with each other.

That is all. The rest is choosing: what is a point, what earns a line, and how much does it weigh. Those choices decide what a picture can tell, far more than the calculation that follows. So these pages are mostly about the choices.

## 🪜 From a sleeve to a picture

```mermaid
flowchart LR
    A["What Discogs says<br>who, what, when, style"] --> B["What counts<br>players, not designers"]
    B --> C["Points and lines<br>with a weight"]
    C --> D["Groups<br>more ties inside than out"]
    D --> E["A picture<br>places, names, colours"]
```

1. [**Who and what counts**](ties.md): which credits make a tie, and who is nobody.
2. [**How alike two albums are**](alike.md): from shared people and styles to one number.
3. [**From alike to galaxies**](galaxies.md): how groups come out of it by themselves, and why they stay where they are.
4. [**People and time**](people.md): the way between two artists, scenes, and careers.
5. [**Places on a map**](maps.md): when a distance means something, and when it does not.
6. [**What a graph can and cannot say**](trust.md): where it goes wrong, and how it was checked.

## 🗺️ Which graph is behind what {#which}

There is not one graph but several, as each question needs other points.

| Question | Points | A line means | Where | In |
| -------- | ------ | ------------ | ----- | -- |
| Who has played with whom? | Artists | A member, another name, or a record together | [Connections](../user/connections.md#connections) | Released |
| Which artists hang together? | Artists | The same | Communities, in [**Everyone at once**](../user/connections.md#everyone) | Released, goes in [v0.10.0](../project/roadmap.md#v0100) |
| How do I get from one artist to another? | Artists and albums | Being on that album, or belonging together | [Connections along albums](../project/features/along-albums.md) | [v0.10.0](../project/roadmap.md#v0100) |
| What belongs with this album? | Albums | Being alike, by people and style | [**Close to it**](../user/collection.md#record), on the page of a record | On the main branch, goes in [v0.10.0](../project/roadmap.md#v0100) |
| What corners does my collection have? | Albums | The same, only the strongest | [The universe](../project/features/universe.md) | [v0.10.0](../project/roadmap.md#v0100) |
| Who kept finding each other? | People | Several albums together within a few years | [Scenes](../project/features/scenes.md) | [v0.10.0](../project/roadmap.md#v0100) |
| Which styles are family? | Styles | Often together on an album, or with one artist | [A map of styles](../project/features/style-map.md) | [v0.11.0](../project/roadmap.md#v0110) |
| Where would an album I miss belong? | Albums | As for the universe | [What you miss](../project/features/open-stars.md) | [v0.11.0](../project/roadmap.md#v0110) |

The other pages explain them all, also those that are not built yet. This table says which are.

**Similar artists**, on the page of an artist, is no graph: it compares the lists of genres and styles of two artists.

## 🎼 One small collection {#example}

The pages use the same made-up collection of six albums. The numbers in them come from the code of the design, not from a guess.

| Album | Who is on it | Styles |
| ----- | ------------ | ------ |
| **Night Ferry** | Vera, Theo, Milo | Hard Bop |
| **Harbour Lights** | Theo, Milo | Hard Bop, Modal |
| **Slow Tide** | Vera, Milo | Modal |
| **Interference** | Ida, Jon | Indie Rock |
| **Noon** | Ida, Rex | Indie Rock, Lo-Fi |
| **Low Sun** | Rex, Vera | Lo-Fi |

Read the lists and you see it already: three jazz records, three rock records, and Vera who is on both sides. A graph does the same for a thousand albums, where nobody can read the lists any more.
