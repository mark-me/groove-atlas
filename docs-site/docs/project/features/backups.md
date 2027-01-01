---
icon: lucide/archive
---

# How many backups to keep

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.19.0](../roadmap.md#v0190) | Done | [#392](https://github.com/mark-me/groove-atlas/issues/392) | [Loading a collection](loading.md) · [Settings in tabs](settings-tabs.md) · [Load by itself](scheduled-load.md) · [D6](../decisions.md#d6) · [D9](../decisions.md#d9) |

## Why

Before each load the app copies the whole database. It removes old copies already, but keeps many: the last days, and one for each week, month and year. With a load each week that grows to 19 copies. For a collection of 1,483 records that is 5 GB, and it grows with the database. The owner cannot change it, nor see it in the app.

## What you see

In the settings, under **Loading**, a part **Backups**: which there are, of when and how large, what they take together, and how much room is left on the disk. And how many the app keeps: the last 3, 5, 10 or 20.

![Backups in the settings: keep the last 5, now 5 backups, together 1.3 GB, with a list of their dates and sizes](../../images/sketches/backups.webp){ loading=lazy }

The picture is a mock-up, and its dates are made up.

## Rules

- **The last five stay**, unless the owner chooses another number: 1.3 GB in the example above instead of 5.
- **A backup is for a load that went wrong.** That is noticed soon. What was worth following over time, such as the value, is in the database itself.
- **One for each day**: of several loads on one day the first stays, which is how it was before all of them. Only the newest of all stays next to it, until a later day has one.
- **Removing comes last**: only when the new backup is whole. A load that cannot make its backup removes nothing.
- **Only backups of the app** are removed, by their name: `collection_`, the date and the time. Before, any file in that folder that ended in `.db` could go, also a copy that the owner put there.
- **The date is the one in the name**, not that of the file, as copying a folder can change that.
- **A lower number counts from the next load on.** The settings say so, and that the oldest then go.
- **The choice is in `settings.yml`** ([D9](../decisions.md#d9)). A file without it has the default.
- **An installation that updates** goes to the default with its first load, and loses its older backups then. The changelog says so under **⚠️ Update notes**, with how to keep them: put them in another folder first.
- **Too little room** for the backup and the copy of a load: the load does not begin, and says how much is needed. Nothing is lost ([D6](../decisions.md#d6)).

## Not included

- **Backups spread over the year**, such as one of each month. It was considered: it takes more room, for backups that hardly anyone goes back to.
- **Smaller backups.** Compressed, a backup of 267 MB is 157 MB, but [going back to one](../../user/troubleshooting.md#restore) is then more than copying a file. Fewer backups save more.
- **Going back with a button.**
- **Backups in another place**, and of `settings.yml`, `hidden.yml` and the like.
- **Removing one by hand** on the page.

## Done when

- [x] After many loads, daily, weekly and monthly, the right backups are left, checked by a test
- [x] A file that is not a backup of the app stays, checked by a test
- [x] When making a backup fails, all others are still there, checked by a test
- [x] Too little room stops a load before it begins, and says why, checked by a test
- [x] The settings show the backups and the room, also when there are none
- [x] The installation page and **Go back to a backup** say what is kept
- [x] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [x] The user guide describes it

## How it could be built {#how}

The rule is in `utils/backups.py`, and the room that a load needs in `utils/manage_db.py`: 2.1 times the database, for the backup and the copy with what a load adds. What is left of an earlier copy counts as free, as it is written over.

How the rule from before this feature worked out, with a database of 267 MB that does not grow:

| A load | After a year | At most |
| ------ | ------------ | ------- |
| Each month | 7 backups, 1.9 GB | 13 backups, 3.5 GB |
| Each week | 15 backups, 4.0 GB | 19 backups, 5.1 GB |
| Each day | 19 backups, 5.1 GB | 21 backups, 5.6 GB |
