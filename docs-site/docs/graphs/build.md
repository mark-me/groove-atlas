---
icon: lucide/hammer
---

# Building a Graph

The sleeves are read, and only the names that count are left. What is on the table now is a list: who is on what. A list is not a graph yet. This page turns it into one, and then into two others, without a single new fact.

## 📋 It starts with a list {#list}

Ron Carter is on Miles Smiles. Wayne Shorter is on Miles Smiles. Ron Carter is on The Low End Theory. Twenty-two of those small facts are all there is for the six records, and you can check each of them on a sleeve.

Nothing in the list says that Miles Smiles and The Low End Theory have anything to do with each other. You have to put two facts together for that: Ron Carter is on the one, *and* on the other. Building a graph is doing that for everything at once.

## 💿 Fold it one way: albums {#albums}

To compare albums, every person who is on two of them becomes a line between those two. The people then disappear into the lines.

<div class="graph-play" data-scene="to_albums"></div>

What happened, in words:

1. **Look for what is shared.** Ron Carter is on four albums, which gives six lines. Miles Davis is on one, which gives none.
2. **Weigh it.** A line gets heavier when what is shared is rare, and lighter when much is not shared. [The next page](alike.md) is about that.
3. **Do it again for the styles**, and add the two.
4. **Keep the strongest.** With six records every line can stay. With a thousand, each album keeps only the ones [that matter most](galaxies.md#strongest).

And there is the line from the shelf: a thin one, from The Low End Theory to the jazz. It is no more than Ron Carter, seen from the side of the records.

## 👥 Fold it the other way: people {#people}

The same list can be folded the other way. Now every album becomes lines between the people on it, and the albums disappear.

<div class="graph-play" data-scene="to_people"></div>

This graph knows other things. It says at once that Herbie Hancock and Ron Carter kept meeting, on all three jazz records, and that everything between left and right goes through Ron Carter. What it no longer says is what they made: The Low End Theory is only a few lines here.

The app looks for [scenes](people.md#scenes) in a graph like this one. There a line has to be earned: one album together is not enough.

## 🏷️ And once more: styles {#styles}

Put the styles in the place of the people, and the list makes a third graph.

<div class="graph-play" data-scene="to_styles"></div>

Here the two sides have nothing to do with each other. If the app looked at styles only, The Low End Theory would be one more hip-hop record, and there would be no story. Jazzy Hip-Hop has the word in its name, but to a computer that is another style, as long as none of your records is both that and Modal.

So none of the three is the true one. Each forgets something, to show something else. Which one to build depends on the question.

## 🤝 Lines that need no folding {#given}

Some ties are not worked out at all, as Discogs simply says them: who is a member of which group, and which two names are the same person. In [the network of artists](../user/connections.md#connections) these are lines as they are. Records made together, and playing on someone else's record, are added to them.

That network also has people without a record of their own in your collection, when they tie others together: who was in two of your bands, who was in one and plays on a record of another artist, or who plays on at least five of your records by more than one artist. Everyone else stays out, or it would be [a grey ball](ties.md) again.

A line in it has no weight, but it does have a kind and, where there is one, a record. That is why you can switch the kinds on and off, and see on which record two people met.

## 🧰 What each graph is made of {#recipes}

| Graph | From | What earns a line | What is left out |
| ----- | ---- | ----------------- | ---------------- |
| Albums, for [the galaxies](galaxies.md) | Who is on them, and their styles | Sharing people or styles, the rarer the heavier | All but the fifteen strongest of each kind |
| People, for [scenes](people.md#scenes) | Who plays on which album, and when | Two albums or more, by two artists or more, within eight years | Producers, and albums with more than forty people |
| Artists, for [families](people.md#families) | What Discogs says of who is in which band, and who plays on which album | Someone who was in both, and plays on an album of yours by each | Members who are on none of your albums, and guests |
| Styles, for [the map](maps.md#springs) | Which styles are on one album, or with one artist | Being together more than now and then | Styles on fewer than three albums, and all but the three closest |
| Artists, for [the network](../user/connections.md#connections) | What Discogs says of them, and the credits | Belonging together, or being on a record together | Who has no record of their own, and does not tie your artists as said above |

The last column is the longest work. Adding lines is easy; a picture gets clear by what you leave out.

## ⏰ When it happens {#when}

At the end of a load, when everything from Discogs is there. The graphs are built one after the other, as some need the one before:

```mermaid
flowchart LR
    A["Who played<br>with whom"] --> B["Which albums<br>are close"]
    B --> C["Which styles<br>are family"]
    C --> D["The galaxies"]
    D --> E["Where the albums<br>you miss belong"]
    E --> F["The scenes"]
    F --> G["The families"]
```

The outcome is kept, so a page only has to look it up. It also means that a graph is as old as your last load: a record you bought today is in it after the next one.

## 🔎 What we know now {#so-far}

There is a line between The Low End Theory and the jazz, and we know what it is made of: one person who is on both sides. What we do not know is whether it means much. That depends on how heavy it is.

## 🚪 From here {#from-here}

- **In the app**: open a record and look at [**Close to it**](../user/collection.md#record). Each album there says who or what the line was made of.
- **In the code**: [Deriving](../developer/discogs-etl.md#deriving) in the developer guide has all steps, in this order.
- **Next**: [How alike two albums are](alike.md)
