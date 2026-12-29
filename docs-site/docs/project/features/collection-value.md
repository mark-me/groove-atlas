---
icon: lucide/chart-line
---

# What the collection is worth

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.6.0](../roadmap.md#v060) | Done | [#44](https://github.com/mark-me/groove-atlas/issues/44) | [Through the years](through-the-years.md) · [Rare and wanted](rare-and-wanted.md) · [Load by itself](scheduled-load.md) · [What the pictures share](index.md#pictures) |

## Why

Discogs shows what your collection is worth today. It does not show how that changed, whether that is because you bought records or because prices moved, and which records did it. Each load already stores the amounts, so the answer grows with every load.

## What you see

A part of **Figures**, with four pictures. Each answers one question, which is its heading, with the answer in a sentence above the picture.

| Question | Picture |
| -------- | ------- |
| **What is it worth?** | A sound wave over time. The line is the middle estimate of Discogs, and the wave around it reaches from the lowest to the highest |
| **What changed it?** | Steps from the amount then to the amount now: what you bought, what rose, what fell, and what left the collection. Each step has its amount |
| **Do your purchases gain or lose?** | Balloons at a horizon. Each record you added is a balloon, in the order in which you added them: above the horizon it is worth more than at the start, below it less. The larger the balloon, the higher the price now |
| **Where does it come from?** | A mixing desk with a slider for each genre. Zero is in the middle: a slider that is up gained, one that is down lost, with the amount and the number of records. You can switch it to decade, format or label |

Choosing a balloon opens its record. Choosing a slider shows its records, those that changed the most first, each with what changed at Discogs: how many more or fewer people want it, and how many more or fewer are for sale.

You choose the period for all but the first picture: since the last load, the last year, or since the first load. It starts with the last year, once there is more than that.

## Rules

**The amounts**

- **Two kinds of amount** are never mixed in one picture. The sound wave has the estimate of Discogs for the whole collection. The others need an amount per record, and use the lowest price it is offered for. The page says which is which, and that they do not add up to the same.
- **It is what sellers ask**, not what you would get. The condition of your copy does not count.

**The currency**

- **You choose it** with `GROOVE_ATLAS_CURRENCY` in `.env`, such as `EUR`. Without it, it is the one of your Discogs account. A code that Discogs does not have is named on **Settings**, and that of your account counts.
- **The prices of the records** are asked from Discogs in that currency, so the app converts nothing itself.
- **The estimate for the whole collection** is in the currency of your account, which the app cannot choose. When that is another one, the sound wave says so. To have both the same, change it at Discogs.
- **After a change** the pictures begin again in the new currency, as two currencies cannot be compared. What was there is kept, and is back when you go back.
- **Each amount** is shown with its currency.
- **Exchange rates** can move a price too, as sellers ask in currencies of their own. The page says so.

**What counts as a gain**

- **The start of a record** is its first price from a load after you added it. For what you had before the first load, that is the first load. The app does not know what you paid, and says so.
- **One odd seller** should not make a balloon fly: a price is the middle one of the last three that were found, as soon as there are three.
- **A record without a price**, as none is for sale, keeps its last one. One that never had a price is counted apart, not as zero.
- **The period of the balloons** is when you added the records. Since the first load has all of them, also those you had before it.
- **Twice as much and half as much** are as far from the horizon, so a gain does not look larger than a loss.
- **A record you have twice** counts twice.
- **A record that came and left** within the period changed nothing.

**What the pictures say**

- **The steps add up**: the amount then, with every step, is exactly the amount now. A record that got its first price later has a step of its own.
- **The sliders add up** too, to what rose and fell in the steps: a record in two genres or on two labels gives each of them half of its change.
- **Up or down is in the place**, not only in the colour, and each amount has a plus or a minus.
- **What changed at Discogs** is next to the price, not given as the cause: the app sees that both changed, not why.
- **With one load** there are only the amounts of now, and the page says that the rest comes with the next loads. With two there is a first comparison.
- **Few loads or few records** say little: a slider with fewer than three records says so. With more than twelve groups, those that changed the least share one slider.
- **A table** below each picture has the same numbers.

## What a load keeps

Each load stores the estimates, and for each record the lowest price, how many are for sale, and how many people have and want it. For this feature it also keeps:

- **The currency** of the price of a record. A price from before that is in the one of your account.
- **Which copies you had** at each load, and when you added them, so a record that left the collection leaves a trace. There is none of records that left before.

This part came first, as it cannot be found again later: a load without it is a gap in the history.

## Not included

An amount for an insurance, a prediction, advice to buy or sell, and changing anything at Discogs ([D2](../decisions.md#d2)).

## Open questions

- **What you paid**: Discogs lets you add a field of your own to your collection, such as a price. If you fill that in, the start of a record can be what you paid. Do you, or would you?
- **The price per condition**: Discogs can suggest a price for each condition of a record, which is steadier than the lowest price. It seems to need the settings of a seller in your account, and one more question to Discogs per record, so a longer load. The proposal is to start with the lowest price.

## Done when

- [x] The amounts of Discogs are read correctly, with their currency and thousands
- [x] A chosen currency, none, and one that does not exist each do what the rules say
- [x] A load keeps the currency and which copies there were, also when it is stopped and goes on
- [x] One load, two, several, and a change of currency each show what the rules say
- [x] The steps add up to the amount now, with a record that was bought, one that left, one without a price and one that is there twice
- [ ] Each picture can be understood without its explanation by someone who has not seen it before
- [x] The pictures can be read on a phone, with the keyboard, and without seeing the colours
