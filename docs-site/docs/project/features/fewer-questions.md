---
icon: lucide/gauge
---

# Fewer questions to Discogs

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.26.0](../roadmap.md#v0260) | Planned | [#471](https://github.com/mark-me/groove-atlas/issues/471) | [Loading a collection](loading.md) · [The loading page](loading-page.md) · [What the collection is worth](collection-value.md) · [Keep the answers of Discogs](keep-the-answers.md) · [New after an update, without a load](new-without-a-load.md) |

## Why

Nearly all the time of a load goes to asking Discogs. [The kept answers](keep-the-answers.md) of a real load, of a collection that was there already, say where: 5,074 questions in 164 minutes.

| What was asked | Questions | Minutes |
| -------------- | --------- | ------- |
| Each record | 1,503 | 50 |
| **The price of each record** | **1,488** | **49** |
| The releases of 50 artists | 1,312 | 39 |
| Details of albums you miss | 485 | 15 |
| Pictures and new artists | 250 | 9 |
| The rest | 36 | 2 |

The records include a few albums you miss that came out in one version only.

The price is in the answer for the record as well, so the second question is not needed. In this load the lowest price was the same in both for 1,480 of the 1,488. How many are for sale was the same for 1,419, and differed by more than one for only one record.

## What you see

A load of a collection that is there already takes about 30 percent less time: here under two hours instead of two and three quarters. A first load gains the same number of minutes, which is a smaller part of it. On the pages nothing changes.

## Rules

- **One question for each record.** The price, how many are for sale, how many people have it and want it, and the rating all come from that answer.
- **The currency stays right.** Discogs gives the price of a record without its currency, so the app has to know which one it asked for:
    - **None chosen** in the settings: that of your account at Discogs, which your profile says (`curr_abbr`).
    - **One chosen**: the record is asked for in that currency.
- **A chosen currency is checked once in each load**, with the first record that has a price: the app asks its price the old way too. When the two differ by more than 5 percent, Discogs did not give the chosen currency. Then this load asks each price apart, as before, and the log says so. A wrong currency must never be stored as the right one.
- **The check is skipped** when the chosen currency is that of your account.
- **A record without a price** has none for sale, as now, and is stored without a currency.
- **The load counts its questions**, for the log only: how many were asked, how many Discogs refused because there were too many, how long the load waited for that, and how long for answers.

One line in the log at the end, and also when the load stops or fails:

```text
Asked Discogs 3,586 questions in 118 minutes: 1,204 refused, 52 minutes waited for that, 41 minutes for answers
```

The numbers in this line are made up.

## What the count is for {#pace}

Discogs allows 60 questions a minute. The load got about 30, in both loads that were looked at: a few at two a second, then 4 to 7 seconds nothing. It looks as if Discogs refuses after a few, and the load then waits longer than needed. An even pace, of one a second, could then make a load up to twice as fast.

But that is not certain. The refusals were not counted so far, and a simulation of the waiting gave 40 to 54 a minute, not 30. Two loads at the same time from the same address could share the limit as well. So first the count, and then [the pace](../ideas.md#loading).

## Not included

- **Another pace**, until the count says what it would bring.
- **Asking for more than one thing at a time.** The limit counts questions, so it does not help.
- **Asking the price of a part of the records in each load.** Then the value of the collection would be a sum of old and new prices.

## Done when

- [ ] A load asks nothing of the marketplace for a record, but for the one check of the currency, checked by a test
- [ ] The price, how many are for sale and the currency are stored as before, checked by a test
- [ ] With a chosen currency the prices are in that one, and when Discogs does not give it they are asked for apart, checked by a test
- [ ] A load that goes on after a stop has the right currency too, checked by a test
- [ ] The log says how many questions a load asked, how many were refused and how long it waited, also when it stops, checked by a test
- [ ] The time that is left still fits, now that a record takes one question
- [ ] The user guide and the developer guide describe it

## How it could be built {#how}

- **`ETLRelease.extract_stats`** reads `lowest_price` and `num_for_sale` from `self.obj_discogs.data`, next to the `community` it has there. In that answer `lowest_price` is a number, and not a value with a currency as at the marketplace.
- **Make sure the answer is in.** The list of the collection gives only a part of a record, and `marketplace_stats` is not what fetches the rest. `extract_companies` does now, also for a record that is there already, so keep it before the stats.
- **The chosen currency** goes on the address of the record, as `?curr_abbr=`, before anything is read of it. The documentation of Discogs has it for a release. It was not tried with a currency other than that of the account, which is why there is a check.
- **Only when it differs** from that of the account. The answers are kept by their address, so those of who chooses nothing stay in the place of the old ones.
- **The currency of the account** is in the profile that `ETLCollection` fetches for the number of records. After a stop `collection_value` is skipped, so read it where it is always asked.
- **After a stop** the check is done again: that is one question.
- **The refusals are hidden** in the client: its `backoff` asks again after an error 429, and waits up to 1, 2, 4, 8 seconds and so on. To count them, turn that off for a load (`backoff_enabled`) and let `PatientFetcher` do the same waiting. Keep the waiting itself as it is, or the count says nothing about today.
- **`SECONDS` in `progress.py`** has 4 seconds for a record, with two questions. Make it fit.
- **`fake_discogs.py`** gives prices at the marketplace only: give them with the release too.
