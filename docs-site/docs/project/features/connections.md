---
icon: lucide/waypoints
---

# Connections

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.1.0](../changelog.md#v010) | Released | — | [User guide](../../user/connections.md#connections) · [Database](../../developer/discogs-etl.md#network) · [D5](../decisions.md#d5) |

## Why

Musicians play in several bands and on each other's records. Following those ties leads from what you know to what you do not.

## What you see

A network of the artists in your collection, which you can walk through and in which you can find the way from one artist to another. The [user guide](../../user/connections.md#connections) describes it.

## Rules

- **Four kinds of tie**, each to switch on or off: another name, a member, together on a record, and on the record of the other.
- **Someone outside your collection** is in the network when they tie your artists together: as a member, group or other name of at least two of them, or by playing on five or more of your records, of more than one artist.
- **Communities** are artists with more ties to each other than to the rest, named after the three most central ones, those in your collection first.
- **The same collection gives the same network**, with everyone in the same place.
- **A collection without ties**, or one loaded before the app had this page, says so.

## Not included

Ties by songwriters, engineers and designers ([D5](../decisions.md#d5)).

Since v0.8.0, the page opens with [the network around one artist](network-page.md). The network of everyone is behind a link.
