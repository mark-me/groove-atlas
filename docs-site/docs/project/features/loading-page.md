---
icon: lucide/orbit
---

# The loading page

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.2.0](../changelog.md#v020) | Released | [#59](https://github.com/mark-me/groove-atlas/issues/59) | [Loading a collection](loading.md) · [User guide](../../user/connect-discogs.md#load) · [How it works](../../developer/web-app.md#progress) |

## Why

A first load takes hours, and its page said little about it: two bars that started over all the time, no idea of the time left, and nothing about what happened after a restart or an error.

## What you see

A record with a ring, like Saturn. A satellite goes round it once during the whole load, and leaves the ring yellow. Stars appear as records come in, and the last step ties them together.

Below it are the record that is being loaded, one bar and one percentage for the whole load, the time left, what is being fetched right now, and the five steps: the value of the collection, records and artists, new releases of your artists, pictures of people, connections.

## Rules

- **The percentage** counts the records that are done. It stays at 99% while the lists of artists are [refreshed](refresh-artists.md), the [pictures of people](people-pictures.md) come in and the connections are made. During the first two, the title says at which artist or person it is.
- **The time left** follows from the last 50 records that were fetched, lists that were refreshed or pictures that came in, and is there after ten. It is a guess: a record with many new artists takes far longer than one without.
- **After a stop** the page says that the load went on where it was. A page that stayed open follows it by itself. What was loaded before does not count for the time left.
- **When Discogs does not answer**, the page says that the load is trying again.
- **After an error** the page says at which record the load stopped, and whether Discogs did not answer or something else went wrong. **Continue** goes on. This is still there when you open the page later.
- **When it is done**, the page says how many records and artists there are, and leads to the collection.
- **Who asked their device for less motion** gets a picture that stands still, apart from the satellite, which moves along with the load.

## Not included

The progress on other pages, and a [message when a load is done](load-message.md).

## Done when

- [x] One bar and one percentage show the whole load, with the time left once that can be said
- [x] The page says so when a load goes on after a stop, waits for Discogs, makes the connections, is done, or has stopped with an error
- [x] The picture follows the load, and stands still for who asked their device for less motion
- [x] A page that stays open follows a load that goes on after a restart
