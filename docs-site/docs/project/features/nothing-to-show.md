---
icon: lucide/satellite-dish
---

# When there is nothing to show

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.13.0](../roadmap.md#v0130) | Done | [#308](https://github.com/mark-me/groove-atlas/issues/308) | [The look of the app](look.md) · [Help on the page itself](help-on-the-page.md) |

## Why

A search that finds nothing gives one line of text, and so does a page without scenes. It says what is not there, and seldom what you can do. Someone who just began, with a small collection, sees this the most.

## What you see

A small picture in the style of the app, one sentence that says why it is empty, and one button for what you can do next:

| Where | Picture | What you can do |
| ----- | ------- | --------------- |
| A search on **Home**, **Artists**, **Records** or **People** | A satellite without a signal | Clear the search |
| **Discover** with a choice that nothing fits | An empty radar | Show everything again |
| **Scenes** without a scene | Loose stars | Read what makes a scene |
| **Rare and wanted** without a record | A queue with nobody in it | Read what counts |
| **Places** that is not on yet | A globe without dots | Go to the switch in the settings |
| A page that is not there | As it is now | Go to **Home** |

## Rules

- **The sentence comes first**, and says why. The picture says nothing that is not in the text, and a screen reader skips it.
- **One button**, and only when it helps. Where a load is what is missing, it leads to the load.
- **Small**: at most a third of the screen high, so the search field stays in sight on a phone.
- **It stands still.** Something that moves asks for attention that an empty page does not deserve.
- **Next to each other**: the picture is left of the sentence, also on a phone. Above each other they take too much of its height.
- **An empty part of a full page** gets no picture. It is left out, as now.
- **A mistake is something else**: a message about what went wrong stays a message.

## Not included

Jokes, and a picture for every page: the table has all of them.

## Done when

- [x] Each place in the table has its picture, sentence and button, checked by a test on the text and the link
- [x] The button does what it says, also without scripts
- [x] The pictures have the colours of [the look](look.md), and fit on a screen of 360 pixels wide
- [x] The user guide has no sentence that an empty page contradicts
