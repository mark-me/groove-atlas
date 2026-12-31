---
icon: lucide/disc-3
---

# What a label released that you do not have

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.14.0](../roadmap.md#v0140) | Planned | [#318](https://github.com/mark-me/groove-atlas/issues/318) | [The page of a label](label-page.md) · [A new page for Discover](discover-page.md) · [D4](../decisions.md#d4) |

!!! note "Still a choice"

    Nothing here is decided. The pictures are mock-ups with a real collection, and the covers in them are blurred. The choice goes in [the issue](https://github.com/mark-me/groove-atlas/issues/318). After it, only what was chosen stays on this page, with its rules and its checks.

## Why

The page of a label is about your own albums. What else it released can lead to artists you do not have yet, which **Discover** cannot: that goes by the artists you have.

## What you see

### Variant A: on the page of a label {#a}

Below your own albums is what you do not have, in two parts. The artists you do not have yet come first.

![The page of a label with two rows of covers: albums by artists that are not in the collection, and albums by artists that are](../../images/sketches/label-missing-a.webp){ loading=lazy }

### Variant B: in Discover {#b}

**Discover** gets the label as a choice, next to the genre and the decade.

![Discover with the label Blue Note chosen, and the covers of what is missing of it](../../images/sketches/label-missing-b.webp){ loading=lazy }

The five albums without a cover are examples, and do not come from Discogs.

## Overlap

What is missing by artists you have is in **Discover** already. New are the artists you do not have.

**Advice: A, and only for labels you turn on.** A load then does not have to fetch the lists of hundreds of labels.

## Rules

- **An album is there once.** Discogs gives the list of a label by pressing, so those of one album have to come together ([D4](../decisions.md#d4)).
- **The load gets the list**, with the access to Discogs that the app has. It needs no key of its own.
- **A stop costs little**: what was fetched is not asked for again ([D6](../decisions.md#d6)).

## Not included

Labels of which you have no record, and the labels that belong to the same company.

## Open questions

- **Which variant**: A, B, both, later, or not at all?
- **Which labels**: only those you turn on with a button on their page, or each label with a number of your albums?
- **How long is a list?** A trial with a few labels has to show how many pressings there are, how well they become one album, and how long a load takes.

## Done when

- [ ] The choice is made
- [ ] The trial has shown what Discogs gives, and how long it takes
- [ ] This page has the rules and the checks of what was chosen
