---
icon: lucide/percent
---

# Quiz: how good is your score

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.26.0](../roadmap.md#v0260) | Planned | [#475](https://github.com/mark-me/groove-atlas/issues/475) | [Guess the record](guess-the-record.md) · [Guess the record: who plays what](guess-roles.md) · [The menu gets a part for playing](play.md) |

## Why

The game counts points, such as "12 points after 5 questions". Nothing says whether that is much: it depends on the game, as an answer is worth up to four points in the one and one in the other.

Its name does not fit either. **Guess the record** has two games, and in the second you guess a musician.

## What you see

Below the answers, in both games:

> **60%** · 12 of 20 points after 5 questions
>
> Guessing blindly gives about 25%.

Before the fifth question there is no percentage yet: "3 of 4 points after 1 question."

The tab under **Play** is called **Quiz**, and the page **Do you know these records?** The percentage is the answer to that. The games keep their names: **Which record is this?** and **Who plays on both?**

## Rules

- **What can be had** is four points for each question of **Which record is this?**, and one for each of **Who plays on both?**
- **The percentage is of the points**, and not of the right answers. So **Make it sharper** costs something here too.
- **From five questions on.** After one question it is 0% or 100% in the second game, which says nothing.
- **A question you pass over counts**, as it does now. Or you would have 100% by answering only what you know.
- **The question that is open** does not count yet.
- **Whole percents.** 100% is there only with all points, and 0% only with none, whatever the rounding says.
- **Guessing blindly gives 25% in both games**: there are four answers, and for a cover you would guess at once, for four points. It is there together with the percentage.
- **Each game has its own score**, as now. They ask something else, so the two together would say nothing.
- **The score is of this game only.** Nothing is kept, as now.
- **No judgement in words**, such as "Well done". The guest who has 20% can see that too.

## The name {#name}

- **Quiz** in the tabs, **Do you know these records?** as the heading and the title of the page. Guests do not have the records, so it is not "your records".
- **The address stays** `/guess`, and so does the place in the guide, `play/#guess`. What someone kept still works.
- **Older pages keep the old name**: the changelog, and the designs of what was released then.

## Not included

- **A best score**, or how it went before: the app would have to keep who played.
- **An end to the game**, after ten questions for instance. You stop when you like.
- **How many were right** next to the points. Two numbers for one game is one too many.

## Done when

- [ ] The score says how many of the points that could be had there are, in both games, checked by a test
- [ ] From five questions on it gives the percentage too, and what guessing blindly gives, checked by a test
- [ ] A question that is passed over counts, checked by a test
- [ ] 100% is there only with all points, and 0% only with none, checked by a test
- [ ] The tab is called **Quiz** and the page **Do you know these records?**, and the address is as it was, checked by a test
- [ ] It works without JavaScript, a screen reader reads the score as a sentence, and it fits a screen of 360 pixels wide and a television
- [ ] The user guide, the README and the screenshots have the new name

## How it could be built {#how}

No new load is needed, and nothing new in the address: what can be had follows from the number of the question.

- **`guess` in `analytics/guess.py`** gives how many questions were asked, which the template works out now, and with it the `most` points and the `share`, None before the fifth. The most is `POINTS[0]` or `POINTS_BOTH` for each.
- **The points come from the address**, so someone can write too many there. Take no more than could be had, or the page says 400%.
- **In `guess.html`** the score is the last line, `.guess-score`. Keep it one sentence for a screen reader, with the percentage in it.
- **The name** is in `PARTS` and `HELP` of `navigation.py`, in the title in `app.py` and in the heading of `guess.html`. `test_navigation.py` has the name of the tab.
- **The guide**: the heading in `play.md` with `{#guess}` kept, the line at the top of that page, and a sentence about the percentage. The text is the one of the **?**, which is at most 150 words and has about that many now. So something has to go.
- **The screenshot** `guess.webp` shows the heading, so make it again.
