---
icon: lucide/chart-line
---

# What the collection is worth

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.5.0](../roadmap.md#v050) | Planned | [#44](https://github.com/mark-me/groove-atlas/issues/44) | [Through the years](through-the-years.md) · [Load by itself](scheduled-load.md) |

## Why

Discogs shows what your collection is worth today, not how that changed. Each load has stored it since the first one.

## What you see

A part of **Figures**: a line over time with the lowest, middle and highest value that Discogs estimates, and the number of records.

## Rules

- **One point per load.** With one load there is no line yet, and the page shows the amounts.
- **The currency** is that of your Discogs account. After a change of currency a new line starts, as amounts in two currencies cannot be compared.
- **It is an estimate** of Discogs, from what was sold there. The page says so.

## Not included

The value of each single record, and amounts for an insurance.

## Done when

- [ ] The amounts of Discogs are read correctly, with their currency and thousands
- [ ] One load, several loads and a change of currency each show what the rules say
