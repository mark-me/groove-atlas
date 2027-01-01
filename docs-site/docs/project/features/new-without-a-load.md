---
icon: lucide/refresh-cw
---

# New after an update, without a load

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.24.0](../roadmap.md#v0240) | Planned | [#470](https://github.com/mark-me/groove-atlas/issues/470) | [Loading a collection](loading.md) · [Explore from your own records](explorer.md) · [Who wrote your music](writers.md) · [Fewer questions to Discogs](fewer-questions.md) · [D6](../decisions.md#d6) |

## Why

A load does two things: it fetches from Discogs, which takes hours, and then works out the rest, such as the galaxies, the scenes and the stars of the explorer. That last part takes half a minute. Yet something new that only needs working out waited for a whole load. The explorer of v0.22.0 was not to be seen until then, while all it needed was there.

This was tried on a copy of a real collection of 1,483 records, last loaded with an older version. Working everything out took 24 seconds and gave all 132,696 stars, without a question to Discogs.

## What you see

After an update you need to do nothing. The app starts as always, with your collection as it was. About half a minute later what is new is there.

Meanwhile, the tab **Loading** of the settings says "Working out what is new in this version. This takes about a minute, and you can go on." A page that has nothing to show yet, such as the explorer, says the same in place of "The next load puts them in their place".

When it does not work, **Loading** says "What is new in this version could not be worked out. The next load does it. The log says why."

## Rules

- **Once for each version of the code.** When nothing in the code has changed, a restart does nothing.
- **Nothing is asked** of Discogs or Wikidata, and it works without access to them.
- **What came from Discogs is not touched.** Only what the app works out itself is made again.
- **The pages keep the old until the new is complete**, as with a load ([D6](../decisions.md#d6)).
- **Stopped halfway?** Then it begins again at the next start. It is never taken for a load that was cut off, as going on with that would ask Discogs for everything.
- **Failed?** It is tried again at the next start, and not each minute. A load works everything out as well.
- **A load goes first.** While one runs, or waits to go on, nothing is worked out apart: it does so itself at its end.
- **A load asked for meanwhile** begins after it.
- **No backup is made**, as nothing is lost that cannot be worked out again. So no older backup goes for it either.
- **Too little room** for a second copy of the database: then it is left out, and the settings say how much it needs.
- **Without a collection** there is nothing to work out.
- **No message** is sent to the phone: that is for a load.

## What it cannot do

Something new that needs more from Discogs still takes a load. The [changelog](../changelog.md) says so for each release. With a page that lacks such data nothing changes: it says that it comes with the next load.

## Not included

- **A button to work it out again.** With the same code and the same data it gives the same, which was tried: a second time changed nothing.
- **Reading [the kept answers](keep-the-answers.md)** for fields that the app did not store before. That could spare a load more often, and is a feature of its own.

## Done when

- [ ] After an update the worker works everything out again once, without a question to Discogs or Wikidata, checked by a test
- [ ] With the same code it does nothing, checked by a test
- [ ] What came from Discogs is the same before and after, checked by a test
- [ ] When it stops halfway or fails, the pages keep what they had, and no load goes on in what it left, checked by a test
- [ ] An unfinished load goes on as before, and a load asked for meanwhile still comes, checked by a test
- [ ] The pages that wait for a load say when it is being worked out, checked by a test
- [ ] The user guide and the developer guide describe it

## How it could be built {#how}

`DiscogsDerive.start` is all there is to run, after `create_tables`. In the trial these two ran as they are.

- **What tells one version from another**: a hash of the Python files of `app_explorer`, kept in a table of one row that `DiscogsDerive` writes last. So a load writes it too. A number that someone has to raise gets forgotten, and `APP_VERSION` is `dev` for who runs from source. A database without the table is from before, so it is worked out.
- **The moment**: in `look_after_loads`, when the worker starts, before it looks for a load that was interrupted. As a Celery task of its own, so it gets a process of its own, as a load does.
- **A copy with its own name**, such as `collection_derive.db`. Not `collection_load.db`: `has_unfinished_load` goes by that name, so a stop would begin a load of hours. What is left of an earlier one is written over. `os.replace` puts it in place, as `replace_db` does.
- **The same lock as a load** (`only_load`), so the two never write over each other's result.
- **Mind `ManageDB.state`.** A load that is asked for gets the number of the file along, and is skipped when that has changed. Working out puts another file in place, so a load that waited for it would be skipped without a word. Let the state go by something that only a load changes, such as the last moment in `collection_value`.
- **Mind `_is_loading` too**, which takes whoever holds the lock for a load. A planned load whose moment falls in that half minute has to come after it, and not wait for a week.
- **The room** it needs is that of one copy, so less than `ROOM`.

Where the time went, on a computer with little else to do:

| What | Seconds |
| ---- | ------- |
| The stars of the explorer | 10.5 |
| Which albums are close to each other | 3.0 |
| The galaxies | 2.5 |
| The other seven | 7.9 |
