---
icon: lucide/users
---

# People and Time

Galaxies are about albums. These three are about people, and each uses the lines in another way.

## 🧭 The way between two artists {#way}

The shortest way over a graph is the one with the fewest steps. With [albums as steps](ties.md#points), everyone on one album is a step apart, also when neither of them made it.

<div class="graph-play" data-scene="way"></div>

There are often several ways that are as short. Then the way over the album with the fewest people wins. Two members of a trio surely know each other; two names in an orchestra of eighty perhaps do not.

A short way is not always a meaningful one. It says that there is a line, not that the music is alike.

## 🎬 Scenes {#scenes}

The same people can be behind records by five artists, and no sleeve says so. A scene is such a group. To find it, people are the points, and a line has to be earned:

- **Together on two albums or more.** Once can be chance.
- **By two artists or more.** Otherwise every band is a scene.
- **Within eight years.** Two people who met in 1967 and again in 1999 did not form a scene.

<div class="graph-play" data-scene="earned"></div>

In this example four players are together in changing line-ups, on four albums by three artists from 1967 to 1970. Bass and guitar are together too, but only on the two albums by one artist. That gives no line, yet the others hold them in one scene.

The same search for [more ties inside than out](galaxies.md#groups) then finds the groups. What remains after that has to have enough people, albums and artists, and must not be mostly one artist: that would be a band with guests.

What is left are the studio musicians, and the circles in which everyone played on everyone's record.

## 🛤️ A career {#careers}

Someone's albums can be in several galaxies. Set out by year, with a track for each galaxy, that shows a working life: who stayed in one corner, who left it, who had two jobs at once.

<div class="graph-play" data-scene="career"></div>

It needs no new graph, only the division of the albums and their years. It does need care with what a track means:

- **The albums by one artist stay on one track.** Discogs can call three albums of a band something else than the rest, which puts them in another galaxy. For the drummer that is no second job.
- **For someone's own albums that is different.** There, another galaxy means that their own music changed.
- **A track has the name of those they played with**, not that of the galaxy.

Each album on it can say why it is where it is: who is on many others there, and which styles it shares with how many.

## 🚪 From here {#from-here}

- **In the app**: [Connections](../user/connections.md#connections) finds the way between two artists, now from artist to artist. The rest is in the designs of [scenes](../project/features/scenes.md) and [careers](../project/features/career.md).
- **In the code**: [The way](../project/features/along-albums.md#code), [the scenes](../project/features/scenes.md#code) and [the careers](../project/features/career.md#code), each with their tests or trial.
- **Next**: [Places on a map](maps.md)
