---
icon: lucide/gem
---

# Rare and wanted

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.6.0](../roadmap.md#v060) | Done | [#45](https://github.com/mark-me/groove-atlas/issues/45) | [What the collection is worth](collection-value.md) · [D2](../decisions.md#d2) |

## Why

Some of your records are hard to find, and you may not know which. Each load stores how many people have a record, how many want it, and what it is offered for.

## What you see

A part of **Figures**: your ten records that many want and few have, each with a queue. In front is one who has it, behind them the people who want it: the longer the queue, the more wanted for how rare it is. Next to it are those two numbers, how many are for sale and the lowest price. Each opens the page of the record.

Below the picture is a table with the first hundred. When a queue would have more than twenty people, each figure stands for more of them, and the page says for how many.

## Rules

- **The order** is how many people want it for each one that has it.
- **From 20 people that want it** a record counts, as with fewer one more or less moves it too far up or down. The page says how many records that leaves out.
- **It is about your pressing**, not the album: a first pressing can be rare while the album is not.
- **The numbers of the last load** count, and the page says from when they are.
- **Nothing for sale** says so, instead of a price of nothing.

## Not included

Selling records, or a message when a price changes ([D2](../decisions.md#d2)).

## Done when

- [x] The order and the numbers are those of the last load
- [x] A record that is not for sale says so
