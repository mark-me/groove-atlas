---
icon: lucide/scale
---

# What a Graph Can and Cannot Say

A picture of a graph always looks convincing. There are always groups, and there is always a story to go with them. These are the reasons to keep looking twice.

## 🕳️ It knows what Discogs knows {#discogs}

- **Who is not named is not there.** Of a jazz record the whole line-up is often known, of a rock record only the band. So jazz has more lines, and looks more connected than it may be.
- **Styles are given by people**, one release at a time. The same band can be Alternative Rock on one album and Indie Rock on the next.
- **No line does not mean no tie.** It means that nobody wrote it down, or that you do not have the record.

## 🏠 It is about your records {#yours}

Every number compares with the rest of your collection. A gap in someone's career is a stretch of which you have nothing. A style that is rare here can be everywhere outside.

That is on purpose: the app is about [your collection](../project/decisions.md#d1), not about all music.

## 🏷️ A name is not a tie {#names}

In a first sketch of [the careers](people.md#careers), a drummer of Nick Cave & The Bad Seeds had a track called "Tindersticks & PJ Harvey". It looked like a discovery. But neither was on any of those albums. Three records of his own band were in the galaxy with that name, as Discogs calls them Indie Rock.

Of 75 careers in that sketch, 51 had one artist on two tracks in this way. Three things came of it, and they hold for every picture:

- **The app says why** something is where it is, in people and styles you can check.
- **What belongs to one artist** is not torn apart where the picture is about people.
- **A signpost is not used as a fact**: a track is named after who was really there.

## 🎲 Would chance do the same? {#chance}

The best question for any pattern is what would come out if there were none. So the trials shuffled something, and looked again.

| Tried | With the real data | By chance | So |
| ----- | ------------------ | --------- | -- |
| Styles as family: does it find albums by the same artist? | 0.84 | 0.79 with family at random, and 0.79 without | It helps |
| "This person moved from one corner to another" | 20 of 75 | 14, with the years shuffled | Not said by the app |
| "In this year one galaxy grew more than in others" | 2 of 6 years | 0.2, with the dates shuffled | Said, when it is clear |

In the first row 0.5 is a guess and 1 is perfect.

Another way is to hide something that is known. For [the albums you miss](../project/features/open-stars.md), 280 albums of a collection were left out as if they were missed: 96% came back in the galaxy they were from. That says that they get the right place, not that you would like them.

## 🧭 How to read it {#reading}

- **A group** is an invitation to look at what is in it, not a verdict.
- **An exception is worth more than the rule.** That jazz is with jazz you knew. The one album that is on the other side is what you came for.
- **When it looks odd, ask why.** The card gives the reason. Often it is a gap at Discogs, which you can fill there, and sometimes it is a record worth playing again.

## 🚪 From here {#from-here}

- **In the app**: something odd on a page? See [When Something Goes Wrong](../user/troubleshooting.md).
- **In the code**: what was tried, with the numbers, is in the designs of [the universe](../project/features/universe.md#tried), [careers](../project/features/career.md#how) and [what you miss](../project/features/open-stars.md#how). What is known to be wrong is in [Known Issues](../project/known-issues.md).
- **Back to** [the overview](index.md)
