---
icon: lucide/gem
---

# Rare and wanted

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.6.0](../roadmap.md#v060) | Planned | [#45](https://github.com/mark-me/groove-atlas/issues/45) | [What the collection is worth](collection-value.md) · [D2](../decisions.md#d2) |

## Why

Some of your records are hard to find, and you may not know which. Each load stores how many people have a record, how many want it, and what it is offered for.

## What you see

A part of **Figures**: your records that many want and few have, with those two numbers, how many are for sale and the lowest price. Each opens the page of the record.

## Rules

- **The order** is how many people want it for each one that has it.
- **It is about your pressing**, not the album: a first pressing can be rare while the album is not.
- **The numbers of the last load** count, and the page says from when they are.
- **Nothing for sale** says so, instead of a price of nothing.

## Not included

Selling records, or a message when a price changes ([D2](../decisions.md#d2)).

## Open questions

- A record that three people have and nine want comes before a famous one. From how many people that want it does a record count?

## Done when

- [ ] The order and the numbers are those of the last load
- [ ] A record that is not for sale says so
